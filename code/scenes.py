"""Score hard-to-observe spatial relationships with a local image/text model.

Only the signed description and the creative enter inference. Each image is
tested against its own description, never against another ad's performance.
The replay path uses only the standard library and recorded observations.
"""

from collections import defaultdict
from hashlib import sha256
import json
import re


MODEL = "Xenova/siglip-base-patch16-224"
REVISION = "4649052661e53c7000355844105f8a1792088239"
GRAPH = "onnx/model_quantized.onnx"
NEUTRAL = "a photo of an advertisement."


def scene_query(directive, brand):
    """Extract physical relationships which isolated Vision tags cannot establish."""
    for clause in re.split(r"[.!?] ", directive.casefold().rstrip(".")):
        if re.search(r"\b(?:not|cannot|outside|excluded|insufficient|separately)\b", clause):
            continue
        subject = re.split(r"(?:^|\b)(?:requires|needs|shows?|must see|window with|must introduce) ", clause)[-1]
        wearing = re.search(r"position of (?:the |a )?(.+?) visible", subject)
        held = re.search(r"the (\w+) with (?:the |a )?(.+?) (?:visibly )?holding it", subject)
        alone = re.search(r"solo (.+?) sequence", subject)
        if wearing and "side" in subject:
            subject = f"a side profile of a person wearing a {wearing[1]}"
        elif held:
            product = re.sub(r"['’]", "", brand.casefold())
            # The person and setting are part of the proof. A product-only
            # close-up can score very highly against a generic holding prompt.
            subject = f"a {held[2]} holding a {product} {held[1]}"
        elif alone:
            subject = "one person alone at a " + alone[1].replace("-", " ")
        elif not re.search(
            r"\b(?:facing|profile|wearing|holding|shared|tilted|leaning|standing|sitting|"
            r"presenter visibly|(?<!-)together|discussion shot)\b", subject
        ):
            continue
        subject = re.split(r" visibly on screen| with the .+ out of frame", subject)[0]
        return f"a photo of {subject.strip()}."
    return ""


def actor_query(query):
    """Check the actor separately so the product cannot dominate both scores."""
    actor = re.match(r"a photo of a (.+?) holding a ", query)
    return f"a photo of a {actor[1]}." if actor else ""


def observation_id(name, frame):
    """Bind the two models' observations to the same asset, timestamp and Vision data."""
    vision = {k: v for k, v in frame.items() if k != "scene"}
    return sha256(json.dumps([name, vision], sort_keys=True).encode()).hexdigest()


def scene_score(name, frame, query):
    scene = frame.get("scene", {})
    if scene.get("revision") != REVISION or scene.get("observation") != observation_id(name, frame):
        return None
    scores = scene["scores"]
    return scores.get(query)


def observe_scenes(results, frames, pairs):
    """Run one ONNX batch per set of shared prompts, in groups of up to eight frames."""
    from placement import requirements, served_frames

    jobs = defaultdict(set)
    for request, evidence in pairs:
        generic, directives = requirements(request, evidence)
        for row in evidence["deliveries"]:
            if not row["eligible"]:
                continue
            rule = directives.get((row["scope_id"], row["ad_id"]), generic)
            query = scene_query(rule, row["brand"])
            if query:
                actor = actor_query(query)
                for path, frame in served_frames(row, results):
                    jobs[path, frame["seconds"]].add(query)
                    if actor:
                        jobs[path, frame["seconds"]].add(actor)
    if not jobs:
        return

    import numpy as np
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from PIL import Image
    from tokenizers import Tokenizer

    def download(filename):
        return hf_hub_download(MODEL, filename, revision=REVISION)

    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    model = ort.InferenceSession(download(GRAPH), sess_options=options, providers=["CPUExecutionProvider"])
    tokenizer = Tokenizer.from_file(download("tokenizer.json"))
    tokenizer.enable_padding(length=64, pad_id=1, pad_token="</s>")
    tokenizer.enable_truncation(max_length=64)
    locations = {pair: path for path, pair in frames.items()}
    observations = {(name, f["seconds"]): f for name, items in results.items() for f in items}
    batches = defaultdict(list)
    for pair, queries in sorted(jobs.items()):
        batches[tuple(sorted(queries))].append(pair)
    for queries, targets in batches.items():
        prompts = (NEUTRAL, *queries)
        encoded = tokenizer.encode_batch(list(prompts))
        tokens = sum(sum(x.attention_mask) for x in encoded)
        ids = np.asarray([x.ids for x in encoded], dtype="int64")
        for start in range(0, len(targets), 8):
            group = targets[start:start + 8]
            images = []
            for key in group:
                with Image.open(locations[key]) as source:
                    image = source.convert("RGB").resize((224, 224), Image.Resampling.BICUBIC)
                    images.append(np.asarray(image).transpose(2, 0, 1))
            pixels = np.asarray(images, dtype="float32") / 127.5 - 1
            values, = model.run(["logits_per_image"], {"input_ids": ids, "pixel_values": pixels})
            batch = sha256(REVISION.encode() + ids.tobytes() + pixels.tobytes()).hexdigest()
            for (name, stamp), logits in zip(group, values, strict=True):
                frame = observations[name, stamp]
                frame["scene"] = {
                    "batch": batch, "tokens": tokens, "revision": REVISION,
                    "observation": observation_id(name, frame),
                    "scores": dict(zip(prompts, (round(float(x), 3) for x in logits), strict=True)),
                }
