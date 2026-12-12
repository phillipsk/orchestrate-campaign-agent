"""Emit one internally consistent run, including per-role usage and evidence traces."""

import csv
from collections import Counter
import json
from pathlib import Path
import tempfile

from specialists import MODEL, REVISION


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def csv_record(plan):
    return {key: encode(value) if key.endswith("_json") else value for key, value in plan.items()}


def usage_report(records, inputs, replay):
    roles = Counter()
    prompts = Counter()
    completions = Counter()
    cached = 0
    for record in records:
        for call in record["language_calls"]:
            if call["mode"] != "local":
                cached += 1
                continue
            roles[call["role"]] += 1
            prompts[call["role"]] += call["input_tokens"]
            completions[call["role"]] += call["output_tokens"]
    n = len(records)
    total = sum(prompts.values()) + sum(completions.values())
    lines = [
        "# Usage for the submitted run", "",
        f"{n} marketing requests. Local inference on Apple silicon. {cached} cached or replayed responses.", "",
        "| Model or role | Calls | Input tokens | Output tokens | Total tokens | Metered USD |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for role in sorted(roles):
        lines.append(f"| {MODEL} · {role} | {roles[role]} | {prompts[role]} | {completions[role]} | "
                     f"{prompts[role]+completions[role]} | 0 |")
    vision_inputs = 0 if replay else inputs
    for name in ("VNRecognizeTextRequest", "VNClassifyImageRequest", "VNDetectFaceRectanglesRequest"):
        lines.append(f"| Apple Vision · {name} | {vision_inputs} | n/a | n/a | n/a | 0 |")
    lines.extend([
        f"| Total | {sum(roles.values()) + 3*vision_inputs} | {sum(prompts.values())} | "
        f"{sum(completions.values())} | {total} | 0 |", "",
        f"Language model calls per request averaged {sum(roles.values())/n:.3f}. "
        f"Mean input and output were {sum(prompts.values())/n:.2f} and {sum(completions.values())/n:.2f} "
        f"tokens per request, or {total/n:.2f} combined. Estimated metered model cost was "
        "USD 0 for the run and USD 0 per request. This excludes hardware, power and development chat.", "",
        f"The run used {inputs} distinct image or frame observations. Vision has no exposed token counter. "
        "Only the language model uses reported text tokens. Each local invocation includes its chat template. "
        "Model responses reused by prompt hash count once.", "",
    ])
    if roles:
        lines.append(f"MLX Community quantization of Qwen3-4B-Instruct-2507. Model revision `{REVISION}`.")
    return "\n".join(lines) + "\n"


def verdict(record):
    req = record["request"]
    plan = record["plan"]
    ev = record["evidence"]
    failed = [k for k, passed in record["checks"].items() if not passed]
    status = "REVIEW — " + ", ".join(failed) if failed else "PASS"
    recap = (f"### {req['case_id']} · {status}\n\n"
             f"Checked {len(ev['deliveries'])} client deliveries and {len(ev['peer_deliveries'])} peer "
             f"records against {ev['brief']['source']} and source data through {req['as_of']}. "
             f"{len(record['checks']) - len(failed)} of {len(record['checks'])} checks passed. "
             f"{plan['rationale']}")
    for test in plan["comparisons_json"]:
        if test["status"] == "analyzed":
            recap += f"\n\n{test['comparison_id']} · {test['finding']}"
        else:
            recap += f"\n\nProposed change — {test['arms'][1].rstrip('.')}. {test['decision_rule']}"
    cited = [ref["source_id"] for ref in plan["evidence_refs_json"]]
    return recap + "\n\nEvidence IDs — " + ", ".join(cited)


def write_run(directory, records, scored, inputs, replay):
    """Write outside the served paths and only publish after serialization succeeds."""
    if not records:
        raise ValueError("No requests were loaded")
    directory.mkdir(parents=True, exist_ok=True)
    filename = "scored.json" if scored else "sample.json"
    with tempfile.TemporaryDirectory(dir=directory) as staging:
        root = Path(staging)
        (root / filename).write_text(encode(records) + "\n", encoding="utf-8")
        if scored:
            with (root / "output.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(records[0]["plan"]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(csv_record(row["plan"]) for row in records)
            evaluation = root / "evaluation"
            evaluation.mkdir()
            with (evaluation / "scored_traces.jsonl").open("w", encoding="utf-8", newline="\n") as traces:
                for row in records:
                    traces.write(encode(row) + "\n")
            intro = ("# Evaluation of the scored run\n\nVerdicts cover source re-reads, metrics, allocation rules, "
                     "citation coverage, comparison arms and priced test feasibility. Creative meaning and the "
                     "persuasiveness of a proposed test still require judgment. See scored_traces.jsonl for every "
                     "check, observed frame, model action and decision.\n\n")
            (evaluation / "evaluation.md").write_text(intro + "\n\n".join(map(verdict, records)) + "\n", encoding="utf-8")
            (evaluation / "usage_report.md").write_text(usage_report(records, inputs, replay), encoding="utf-8")
            (directory / "evaluation").mkdir(exist_ok=True)
            for path in evaluation.iterdir():
                path.replace(directory / "evaluation" / path.name)
            (root / "output.csv").replace(directory / "output.csv")
        (root / filename).replace(directory / filename)
