"""Cross-check divisible allocations against every vertex of a small linear program.

Only the dollar solver is under test. The evaluator supplies the original
source rows, measured outcomes and dated terms. Creative eligibility is taken
as given from each trace. Fixed menus and whole reservations need separate
enumeration and are counted but skipped. Everything is read-only.
"""

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from fractions import Fraction
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from evaluation.decision import facts, metric_key, shared_limit
from evaluation.sources import AuditDataset, latest_limits


def intersection(boundaries):
    """Solve n simultaneous equalities using exact arithmetic. Skip singular sets."""
    matrix = [list(map(Fraction, (*coefficients, limit))) for coefficients, limit in boundaries]
    for j in range(len(matrix)):
        pivot = next((i for i in range(j, len(matrix)) if matrix[i][j]), None)
        if pivot is None:
            return None
        matrix[j], matrix[pivot] = matrix[pivot], matrix[j]
        base = matrix[j] = [x / matrix[j][j] for x in matrix[j]]
        for i, row in enumerate(matrix):
            if i != j and row[j]:
                matrix[i] = [x - row[j] * y for x, y in zip(row, base)]
    return [row[-1] for row in matrix]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def optimum(yields, limits, booked):
    """Check that no vertex in the continuous relaxation beats the cent-valued plan."""
    def feasible(point):
        return all(dot(weights, point) <= limit for weights, limit in limits)

    if not feasible(booked):
        return "violates a spend limit"
    achieved = dot(yields, booked)
    for selected in combinations(limits, len(yields)):
        vertex = intersection(selected)
        if vertex is not None and feasible(vertex) and dot(yields, vertex) > achieved:
            return f"better allocation in cents {vertex}"
    return None


def cents(amount):
    scaled = Fraction(str(amount)) * 100
    if scaled.denominator != 1:
        raise ValueError("Fractional cent")
    return int(scaled)


def verify(request, source, trace):
    plan = trace["plan"]
    budget = cents(request["budget_usd"])
    lines = plan["allocations_json"]
    booked = {metric_key(line): cents(line["allocation_usd"]) for line in lines}
    balance = cents(plan["unallocated_budget_usd"])
    if (len(booked) != len(lines) or any(x <= 0 for x in booked.values())
            or balance < 0 or sum(booked.values()) + balance != budget):
        return "invalid ledger"

    question = request["question"].lower()
    if re.search(r"fixed booking options|no partial blocks|full-budget alternatives", question):
        return "discrete"
    groups = defaultdict(list)
    permissions = trace["evidence"]["creative_eligibility"]
    for row in source["deliveries"]:
        groups[row["scope_id"], row["ad_id"]].append(row)
    limits = latest_limits(source["limits"])
    minimum = re.search(r"at least (\d+) confirmed outcomes", question)
    yields, caps, scopes = {}, {}, {}
    for key, rows in groups.items():
        if any(not row["eligible"] or not permissions.get(row["delivery_id"], {}).get("allowed", True)
               for row in rows):
            continue
        if "zero live-mode misroutes" in question:
            reports = [[s for s in row["secondary_reports"] if s["metric"] == "live_mode_misrouting_rate"]
                       for row in rows]
            if any(not r or r[-1]["numerator"] != 0 or not r[-1]["denominator"] for r in reports):
                continue
        limit = limits.get(key, {})
        result = facts(request, rows, limit)
        count, spend = result["count"], result["spend"]
        if (not result["secondary"][2] or not spend or not count or count < (int(minimum[1]) if minimum else 1)
                or result["primary"] is None or result["primary"] <= 0):
            continue
        value = result["primary"] if request["objective"] == "net_value" else count
        yields[key] = Fraction(value) / Fraction(spend)
        caps[key] = budget if limit.get("max_spend_usd") is None else cents(limit["max_spend_usd"])
        if limit.get("remaining_capacity") is not None:
            caps[key] = min(caps[key], cents(spend) * limit["remaining_capacity"] // count)
        if rows[0]["scope_cap"] is not None:
            scopes[key[0]] = cents(rows[0]["scope_cap"])
    if not booked.keys() <= yields.keys():
        return "ineligible line"
    if len(yields) > 6:
        raise ValueError("Use a general LP solver for a larger candidate set")

    ads, shared_cap = shared_limit(request)
    bounds = [([1] * len(yields), budget)]
    for key, cap in caps.items():
        column = [int(k == key) for k in yields]
        bounds.extend([(column, cap), ([-v for v in column], 0)])
    for scope, cap in scopes.items():
        bounds.append(([int(k[0] == scope) for k in yields], cap))
    if ads:
        bounds.append(([int(k[1] in ads) for k in yields], cents(shared_cap)))
    return optimum(list(yields.values()), bounds, [booked.get(key, 0) for key in yields])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Path to scored.json, scored_traces.jsonl or sample.json")
    parser.add_argument("--dataset", type=Path, default=ROOT / "dataset")
    parser.add_argument("--samples", action="store_true")
    args = parser.parse_args()
    dataset = AuditDataset(args.dataset)
    filename = "sample_marketing_requests.csv" if args.samples else "marketing_requests.csv"
    with (args.dataset / filename).open(encoding="utf-8", newline="") as handle:
        expected = {r["case_id"] for r in csv.DictReader(handle)}
    with args.run.open(encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle] if args.run.suffix == ".jsonl" else json.load(handle)
    seen, failed, discrete = set(), 0, 0
    for trace in records:
        case = trace["request"]["case_id"]
        if case in seen or trace["request"] != dataset.requests[case] or trace["plan"]["case_id"] != case:
            raise ValueError(f"Duplicate or altered request {case}")
        seen.add(case)
        request = dataset.requests[case]
        reason = verify(request, dataset.case(request), trace)
        if reason == "discrete":
            discrete += 1
        elif reason:
            print(case, reason)
            failed += 1
    if expected != seen:
        raise ValueError(f"Coverage mismatch {expected ^ seen}")
    print(f"{len(seen)} ledgers checked, {len(seen) - discrete} divisible, {discrete} discrete, {failed} failed")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
