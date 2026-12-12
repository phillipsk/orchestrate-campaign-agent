"""Build campaign plans from dated evidence, signed constraints and creative clearances."""

import argparse
import csv
import json
from collections import defaultdict
from contextlib import closing
from itertools import islice
from pathlib import Path

from bookings import Placement, allocate, disqualification
from comparisons import add_experiment_context, analyze_comparisons, peer_context
from creative import inspect_media, propose_creative
from design import commission
from evaluation.main import AuditDataset, evaluate
from placement import prepare_creative
from reports import write_run
from specialists import LocalStudio
from evidence import open_dataset, requirements, retrieve
from explanation import citations, rationale
from metrics import measure, money


ROOT = Path(__file__).resolve().parents[1]


def plan(request, evidence):
    groups = defaultdict(list)
    for row in evidence["deliveries"]:
        groups[row["scope_id"], row["ad_id"]].append(row)

    if "requirements" not in evidence:
        evidence["requirements"] = requirements(request)
    rules = evidence["requirements"]
    limits = {
        (row["scope_id"], row["ad_id"]): row
        for row in evidence.get("active_limits", evidence["limits"])
    }
    evidence["active_limits"] = list(limits.values())
    placements = []
    for (scope, ad), rows in groups.items():
        limit = limits.get((scope, ad))
        metric = {
            "ad_variant_id": ad, "scope": {"scope_id": scope},
            **measure(rows, request, limit, rules),
        }
        item = Placement(rows, metric, limit)
        item.exclusion = disqualification(item, evidence)
        placements.append(item)

    decision = allocate(placements, request, rules)
    remaining = money(request["budget_usd"]) - sum(item.amount for item in placements)
    allocations = [
        {"ad_variant_id": item.ad, "scope": {"scope_id": item.scope}, "allocation_usd": float(item.amount)}
        for item in placements if item.amount
    ]
    comparisons = analyze_comparisons(request, evidence, measure)
    refs = citations(request, evidence)
    for comparison in comparisons:
        if comparison["comparison_id"]:
            refs[comparison["comparison_id"]] = comparison["finding"]
    return {
        "case_id": request["case_id"],
        "allocations_json": allocations,
        "unallocated_budget_usd": float(remaining),
        "decision_metrics_json": [item.metric for item in placements],
        "creative_recommendations_json": [],
        "comparisons_json": comparisons,
        "evidence_refs_json": [{"source_id": source, "detail": detail} for source, detail in refs.items()],
        "rationale": rationale(request, evidence, placements, remaining, decision),
    }


def analyze(request, evidence, inspected, studio, audit):
    calls = []
    prepare_creative(request, evidence, inspected)
    result = plan(request, evidence)
    propose_creative(request, evidence, result, inspected)
    add_experiment_context(evidence, result)
    peer = peer_context(request, evidence, result)
    commission(request, evidence, result, peer, studio, calls)
    checks = evaluate(request, evidence, result, audit)
    return {"request": request, "evidence": evidence, "plan": result, "checks": checks,
            "language_calls": calls}


def load_pairs(dataset, scored, limit):
    briefs = {}
    for path in (dataset / "campaign_briefs").glob("*.md"):
        brief = path.read_text(encoding="utf-8")
        campaign = next(line.split("`")[1] for line in brief.splitlines() if "Campaign ID" in line)
        briefs[campaign] = {"source": path.name, "text": brief}
    request_file = "marketing_requests.csv" if scored else "sample_marketing_requests.csv"
    with (dataset / request_file).open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        requests = list(reader if scored else islice(reader, limit))
    with closing(open_dataset(dataset)) as connection:
        return [(req, retrieve(connection, req, briefs)) for req in requests]


def replay_inputs(path):
    """Replay perception and language calls only. Rebuild decisions from the supplied inputs."""
    with path.open(encoding="utf-8") as handle:
        traces = [json.loads(line) for line in handle]
    media = defaultdict(dict)
    for trace in traces:
        for name, observations in trace["evidence"]["media"].items():
            for obs in observations:
                media[name][obs["seconds"]] = obs
    images = {name: [frames[key] for key in sorted(frames)] for name, frames in media.items()}
    return images, LocalStudio(traces)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "dataset")
    parser.add_argument("--limit", type=int, default=1, help="Number of sample requests to run")
    parser.add_argument("--scored", action="store_true", help="Run all official scored requests")
    parser.add_argument("--vision", action="store_true", help="Inspect local creative files on macOS")
    parser.add_argument("--studio", action="store_true", help="Run MLX design and review agents")
    parser.add_argument("--replay", type=Path, help="Use recorded local model observations and drafts")
    parser.add_argument("--run-dir", type=Path, default=ROOT / "runs")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    if args.replay and (args.vision or args.studio):
        parser.error("Use a live model run or a replay")
    pairs = load_pairs(args.dataset, args.scored, args.limit)
    if args.replay:
        inspected, studio = replay_inputs(args.replay)
    else:
        inspected = inspect_media(args.dataset, [], pairs) if args.vision else {}
        studio = LocalStudio() if args.studio else None
    audit = AuditDataset(args.dataset)
    records = []
    for request, evidence in pairs:
        records.append(analyze(request, evidence, inspected, studio, audit))
        if len(records) % 50 == 0:
            print(f"Evaluated {len(records)} of {len(pairs)} requests", flush=True)
    image_inputs = sum(map(len, inspected.values()))
    write_run(args.run_dir, records, args.scored, image_inputs, bool(args.replay))
    passed = sum(all(record["checks"].values()) for record in records)
    calls = sum(call["mode"] == "local" for r in records for call in r["language_calls"])
    print(f"{passed}/{len(records)} passed. {image_inputs} visual observations and {calls} local language calls.")
    return int(passed < len(records))


if __name__ == "__main__":
    raise SystemExit(main())
