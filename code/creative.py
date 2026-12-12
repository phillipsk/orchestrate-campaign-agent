"""Ground placement approvals, creative suggestions and peer comparisons in local assets."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import subprocess
import tempfile

from comparisons import cite
from design import best_base, test_requested
from placement import media_files, prepare_creative, served_frames, timestamp


def frames_for_delivery(row):
    segments = row.get("segments", [])
    if not segments:
        return {0, 500, 1000, 3000, 5000, 7500, 9500}
    stamps = set()
    first = min(item["segment_start_ms"] for item in segments)
    for segment in segments:
        start, end = segment["segment_start_ms"], segment["segment_end_ms"]
        if end > start:
            stamps.add((start + end) // 2)
            if start == first:
                stamps.add(start + min((end - start) // 4, 250))
    return stamps


def _extract(job):
    media, millis, frame = job
    subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{millis / 1000:.3f}",
         "-i", str(media), "-vf", "scale=iw*2:ih*2:flags=lanczos", "-frames:v", "1", str(frame)],
        check=True,
    )


def inspect_media(dataset, media_paths, pairs=()):
    """Run local models once for each still and unique requested timestamp."""
    filenames = {name.strip() for path in media_paths for name in path.splitlines() if name.strip()}
    selected = defaultdict(set)
    for _, evidence in pairs:
        for row in evidence["deliveries"] + evidence.get("peer_deliveries", []):
            for name in media_files(row):
                filenames.add(name)
                if name.lower().endswith(".mp4"):
                    selected[name].update(frames_for_delivery(row))
    results = defaultdict(list)
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        inspector = scratch / "inspect-media"
        subprocess.run(
            ["swiftc", str(Path(__file__).with_name("inspect_media.swift")), "-o", str(inspector)],
            check=True,
        )
        frames = {}
        media_root = (dataset / "media").resolve()
        jobs = []
        for index, name in enumerate(sorted(filenames)):
            media = (dataset / name).resolve()
            if not media.is_relative_to(media_root) or not media.is_file():
                raise ValueError(f"Expected a local creative in the supplied media directory: {name}")
            if media.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                frames[str(media)] = (name, None)
            elif media.suffix.lower() == ".mp4":
                for millis in sorted(selected[name] or frames_for_delivery({})):
                    output = scratch / f"{index}-{millis}.png"
                    jobs.append((media, millis, output))
                    frames[str(output)] = (name, millis / 1000)
        with ThreadPoolExecutor(max_workers=4) as workers:
            list(workers.map(_extract, jobs))
        # Some short videos end before the default sampling horizon.
        existing = [path for path in frames if Path(path).is_file()]
        if existing:
            inspected = json.loads(subprocess.check_output([str(inspector), *existing]))
            for frame, data in inspected.items():
                name, stamp = frames[frame]
                results[name].append({"seconds": stamp, **data})
    for observations in results.values():
        observations.sort(key=lambda row: row["seconds"] if row["seconds"] is not None else -1)
    return dict(results)


def _segment_edit(row, observed, inspected, refs):
    """Use observed clicks per playback to prioritize an edit, never to justify spend."""
    segments = sorted((s for s in row.get("segments", [])
                       if s["playbacks_at_start"] and s["cta_clicks"] is not None),
                      key=lambda item: item["segment_start_ms"])
    if len(segments) < 2:
        return None

    def rate(s):
        return 100 * s["cta_clicks"] / s["playbacks_at_start"]

    later = max(segments[1:], key=rate)
    choices = [(name, frame) for name, frame in served_frames(row, inspected)
               if frame["seconds"] is not None and
               later["segment_start_ms"] <= round(frame["seconds"] * 1000) < later["segment_end_ms"]]
    if not choices:
        return None
    name, frame = max(choices, key=lambda item: len(item[1]["text"]))
    stamp = timestamp(frame["seconds"])
    detail = " / ".join(frame["text"][:8] or frame["labels"][:4])
    if not detail:
        return None
    findings = []
    for segment in (segments[0], later):
        start, end = segment["segment_start_ms"] / 1000, segment["segment_end_ms"] / 1000
        finding = (f"{start:g}–{end:g}s had {segment['cta_clicks']} CTA clicks from "
                   f"{segment['playbacks_at_start']} starts ({rate(segment):.2f} per 100)")
        refs.append({"source_id": segment["segment_report_id"], "detail": finding})
        findings.append(finding)
    observed.update(source_id=name, timestamp_ms=round(frame["seconds"] * 1000),
                    reference=f"{name} at {stamp}. {detail}. " + ". ".join(findings) + ".")
    return "opening shot", f"Test the scene at {stamp} as the opening. Judge the edit on settled client outcomes."


def _edit(question, row, observed, gated):
    directive = observed["reason"]
    copy = row["ad_copy"] or ""
    if gated:
        if not observed["allowed"]:
            return "placement approval", "Hold the supplied creative. " + directive
        if "top " in directive and "%" in directive:
            crop = re.search(r"top (\d+)%", directive)
            if crop:
                return "artwork crop", (f"Use only the top {crop[1]}% to remove the conflicting store address. "
                                        "Preserve the supplied local caption and CTA.")
        return "approved placement", "Retain the matching placement features. " + directive
    if re.search(r"opening[ -](?:shot|scene|visual)", question) and observed["timestamp_ms"]:
        stamp = timestamp(observed["timestamp_ms"] / 1000)
        return "opening shot", f"Test moving the moment at {stamp} to the opening."
    if copy:
        # Contrast the same action in question and statement form without changing eligibility.
        line = re.split(r"(?<=[.?!])\s+|\n", copy.strip(), maxsplit=1)[0]
        form = "a direct statement" if line.endswith("?") else "a question"
        return "opening copy", f"Rephrase the first line “{line}” as {form}. Preserve the same meaning and conditions."
    return "layout", "Test a closer view of the featured subject while preserving the approved offer."


def _peer_hypothesis(peer, row, inspected):
    """Transfer one presentation technique. Use only the client's offer and audience."""
    copy = peer["ad_copy"] or ""
    brand = peer["brand"]
    client = row["brand"]
    frames = [frame for _, frame in served_frames(peer, inspected)]
    headline = " ".join(line for frame in frames for line in frame["text"][:2])
    tags = {tag.replace("_", " ") for frame in frames for tag in frame["labels"]}
    if re.search(r"delivery|shipping", copy, re.I) and re.search(r"discount|% off", copy, re.I):
        return (
            "delivery message",
            "Lead with a request to check local delivery eligibility. Keep all current offer terms.",
            f"{brand} bundles a delivery benefit with a discount. Isolate the delivery cue without matching its incentive.",
        )
    if re.search(r"gift|Christmas|holiday", copy, re.I):
        return (
            "occasion framing",
            "Lead with the holiday occasion in the headline while retaining the product and conditions.",
            f"{brand} frames the product around the recipient. Test whether a gift context qualifies interest.",
        )
    if re.search(r"tested|reviewer|demonstration", copy, re.I):
        return (
            "product demonstration",
            "Lead with a close-up of the advertised product in use instead of a wide lifestyle shot.",
            f"{brand} uses a demonstration claim. Show the client's product in use without importing an endorsement.",
        )
    if re.search(r"eligible|participating|exclusions", copy + " " + headline, re.I):
        cue = "size availability" if "size" in (row["ad_copy"] or "").lower() else "eligibility"
        return (
            "eligibility cue",
            f"Move the {client} {cue} check to the headline, keeping the same offer.",
            f"{brand} qualifies availability in its copy. Make the client's own qualification visible earlier.",
        )
    if "drinking glass" in tags or "cup" in tags:
        return (
            "product framing",
            f"Use a tighter crop around the existing {client} drink. Keep its original presentation and offer.",
            f"{brand} makes the drink a visual anchor. Test its prominence with the client's own product.",
        )
    if re.search(r"set ?up|start|workflow", copy, re.I):
        return (
            "headline structure",
            "Break the existing headline into two short clauses covering the first action and the intended result.",
            f"{brand} pairs setup and payoff. The same structure could clarify the client's first step.",
        )
    if headline:
        return (
            "on-screen emphasis",
            "Increase the contrast of the current on-screen headline against its background.",
            f"{brand} foregrounds “{headline[:60]}”. Test the visibility of the client's existing message.",
        )
    return (
        "opening copy",
        "Move the qualifying action into the first sentence, preserving the existing CTA and terms.",
        f"{brand} opens with “{copy.split('.')[0][:72]}”. Compare which action the client should highlight first.",
    )


def propose_creative(request, evidence, result, inspected):
    """Pick a grounded creative reference even when today's rollout is on hold."""
    question = request["question"]
    approved = evidence["creative_eligibility"]
    trial = test_requested(request, evidence, result)
    repeat = "apply the proposed creative edit" in question.lower()
    if not (approved or trial or repeat):
        return
    row = best_base(request, evidence, result) if trial else None
    observations = evidence["creative_observations"]
    if not row:
        candidates = [d for d in evidence["deliveries"] if d["eligible"]]
        if not candidates:
            return
        funded = {(item["scope"]["scope_id"], item["ad_variant_id"]) for item in result["allocations_json"]}
        row = max(candidates, key=lambda d: (
            (d["scope_id"], d["ad_id"]) in funded,
            observations[d["delivery_id"]]["allowed"],
            d["delivery_id"] in approved,
            observations[d["delivery_id"]]["score"],
        ))
    observed = observations[row["delivery_id"]].copy()
    refs = result["evidence_refs_json"]
    edit = None
    if row.get("segments") and re.search(r"per 100|segment report|opening-shot", question, re.I):
        edit = _segment_edit(row, observed, inspected, refs)
    if not edit:
        edit = _edit(question.lower(), row, observed, row["delivery_id"] in approved)
    if repeat:
        action = "Keep the funded version" if result["allocations_json"] else "Defer rollout"
        edit = "tested creative", f"{action} under the measured comparison and current booking limits."
    if row["ad_copy"] and row["delivery_id"] not in approved and (
        repeat or re.search(r"testable sentence|verification.message|verification instruction|opening[ -]line|"
                            r"sentence about verification|first line|opening.copy|text.only|delivery.message",
                            question, re.I)
    ):
        observed.update(source_id=row["ad_id"], timestamp_ms=None, reference=row["ad_copy"])
    if not observed["reference"]:
        return
    recommendation = {
        "ad_variant_id": row["ad_id"], "delivery_id": row["delivery_id"],
        "element": edit[0], "proposed_change": edit[1], "reference": observed["reference"],
    }
    if observed["timestamp_ms"] is not None:
        recommendation["timestamp_ms"] = observed["timestamp_ms"]
    result["creative_recommendations_json"].append(recommendation)
    cite(result, observed["source_id"], observed["reference"])
    if evidence.get("peer_deliveries") and "peer" in question.lower():
        peers = evidence["peer_deliveries"]
        named = set(re.findall(r"\bdelivery_\d+\b", question))
        peer = next((d for d in peers if d["delivery_id"] in named), peers[0])
        clue = observations[peer["delivery_id"]]
        if clue["reference"]:
            recommendation["peer_reference"] = clue["reference"]
            element, change, inspiration = _peer_hypothesis(peer, row, inspected)
            if "delivery-message" not in question.lower():
                recommendation.update(element=element, proposed_change=change, peer_inspiration=inspiration)
            cite(result, clue["source_id"], clue["reference"])
            cite(result, peer["delivery_id"], inspiration)
            if peer["ad_copy"]:
                cite(result, peer["ad_id"], f"{peer['brand']} copy “{peer['ad_copy']}”")
