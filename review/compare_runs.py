"""Compare actual rollout decisions separately from differences in wording and test plans."""

import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path


def read(path):
    with path.open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream] if path.suffix == ".jsonl" else json.load(stream)
    rows = {r["request"]["case_id"]: r for r in records}
    if not rows or len(rows) != len(records):
        raise ValueError("An empty run or duplicate request makes the comparison invalid")
    return rows


def ledger(record):
    budget = Decimal(record["request"]["budget_usd"])
    plan = record["plan"]
    placements = plan["allocations_json"]
    lines = {(a["scope"]["scope_id"], a["ad_variant_id"]): Decimal(str(a["allocation_usd"]))
             for a in placements}
    held = Decimal(str(plan["unallocated_budget_usd"]))
    if (len(lines) != len(placements) or held < 0 or sum(lines.values()) + held != budget
            or any(a <= 0 or a != a.quantize(Decimal(".01")) for a in lines.values())):
        raise ValueError(f"Bad ledger for {record['request']['case_id']}")
    return lines, held


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    rows = read(args.candidate)
    baseline = read(args.baseline) if args.baseline else rows
    if rows.keys() != baseline.keys():
        raise ValueError("Request coverage changed")
    status, tests, peers, diffs = Counter(), Counter(), Counter(), Counter()
    changed, failed = [], []
    for case, record in rows.items():
        old = baseline[case]
        if record["request"] != old["request"] or record["plan"]["case_id"] != case:
            raise ValueError(f"Different request for {case}")
        booked, held = ledger(record)
        if ledger(old) != (booked, held):
            changed.append(case)
            print(case, "before", ledger(old), "after", (booked, held))
        if not record["checks"] or not all(record["checks"].values()):
            failed.append(case)
        status["fully held" if not booked and held else "partly held" if held else "fully allocated"] += 1
        p = record["plan"]
        diffs.update(k for k in p if p[k] != old["plan"].get(k))
        peers.update(ref["benchmark_use"] for ref in p["evidence_refs_json"] if "benchmark_use" in ref)
        for test in p["comparisons_json"]:
            tests[test["status"]] += 1
            if test["status"] != "proposed":
                continue
            if Decimal(str(test["available_for_test_usd"])) != held:
                raise ValueError(f"Test balance differs for {case}")
            if "estimated_cost_usd" in test:
                tests["priced"] += 1
                tests["affordable"] += int(test["fits_budget"])
            if "slots" in test:
                tests["scheduled"] += 1
                tests["feasible slot"] += int(bool(test["selected_slot"]))
    print(len(rows), "requests", dict(status))
    print("Tests", dict(tests))
    print("Peer uses", dict(peers))
    print("Rows with changed fields", dict(diffs))
    print(len(changed), "changed ledgers")
    print("Failed recorded checks", failed)
    return int(bool(changed or failed))


if __name__ == "__main__":
    raise SystemExit(main())
