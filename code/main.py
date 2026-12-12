"""Retrieve cutoff-safe evidence and evaluate a conservative cost-per-outcome baseline."""

import argparse
import csv
import json
import operator
import sqlite3
from collections import defaultdict
from decimal import Decimal, ROUND_DOWN
from itertools import islice

from evaluation.main import evaluate
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATABASES = (
    "ads", "delivery_report", "outcome_reports", "secondary_reports",
    "case_scopes", "ad_limits", "ab_tests", "video_segment_metrics",
)
COMPARATORS = {"<=": operator.le, ">=": operator.ge, "<": operator.lt, ">": operator.gt}


def open_dataset(dataset):
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    for name in DATABASES:
        path = (dataset / f"{name}.sqlite").resolve()
        connection.execute(f"ATTACH DATABASE ? AS {name}", (path.as_uri() + "?mode=ro",))
    return connection


def retrieve(connection, request, briefs):
    cutoff = request["as_of"]
    deliveries = connection.execute("""
        SELECT d.*, s.eligible, s.max_spend_usd AS scope_cap, s.country,
               s.region, s.audience, s.channel, a.ad_copy, a.cta, a.media_path
        FROM case_scopes s JOIN delivery_report d USING (scope_id)
        JOIN ads a USING (ad_id)
        WHERE s.case_id = ? AND a.campaign_id = ? AND a.ad_source = 'campaign'
          AND d.delivery_date <= ?
        ORDER BY d.delivery_id
    """, (request["case_id"], request["campaign_id"], cutoff)).fetchall()
    evidence = []
    for delivery in deliveries:
        delivery_id = delivery["delivery_id"]
        outcome = connection.execute("""
            SELECT * FROM outcome_reports
            WHERE delivery_id = ? AND event = ? AND stage = 'outcome' AND reported_on <= ?
            ORDER BY reported_on DESC LIMIT 1
        """, (delivery_id, request["success_event"], cutoff)).fetchone()
        secondary = connection.execute("""
            SELECT * FROM secondary_reports
            WHERE delivery_id = ? AND metric = ? AND reported_on <= ?
            ORDER BY reported_on DESC LIMIT 1
        """, (delivery_id, request["secondary_metric"], cutoff)).fetchone()
        evidence.append({
            **dict(delivery),
            "outcome": dict(outcome) if outcome else None,
            "secondary": dict(secondary) if secondary else None,
        })
    comparisons = connection.execute("""
        SELECT t.* FROM ab_tests t JOIN delivery_report d USING (delivery_id)
        WHERE t.comparison_id IN (
            SELECT relevant.comparison_id FROM ab_tests relevant
            JOIN delivery_report delivery USING (delivery_id)
            JOIN case_scopes scope USING (scope_id)
            WHERE scope.case_id = ?
        ) AND NOT EXISTS (
            SELECT 1 FROM ab_tests pending
            JOIN delivery_report delivery USING (delivery_id)
            WHERE pending.comparison_id = t.comparison_id
              AND (pending.reported_on > ? OR delivery.delivery_date > ?)
        )
        ORDER BY comparison_id, arm_id, delivery_id
    """, (request["case_id"], cutoff, cutoff))
    limits = connection.execute("""
        SELECT l.* FROM ad_limits l JOIN case_scopes s USING (scope_id)
        WHERE s.case_id = ? AND l.reported_on <= ? AND l.effective_on <= ?
        ORDER BY effective_on, reported_on, limit_id
    """, (request["case_id"], cutoff, cutoff))
    return {
        "brief": briefs.get(request["campaign_id"]),
        "deliveries": evidence,
        "comparisons": [dict(row) for row in comparisons],
        "limits": [dict(row) for row in limits],
    }


def report_status(reports, field):
    if any(report and report[field] is None and report["settles_on"] for report in reports):
        return "pending"
    if any(report is None or report[field] is None for report in reports):
        return "unavailable"
    return "confirmed"


def measure(rows, request):
    outcomes = [row["outcome"] for row in rows]
    secondary = [row["secondary"] for row in rows]
    primary_status = report_status(outcomes, "count")
    secondary_status = report_status(secondary, "numerator")
    spend = sum(row["spend_usd"] for row in rows)
    count = sum(row["count"] for row in outcomes) if primary_status == "confirmed" else None
    cost = spend / count if count and request["objective"] == "cost_per_outcome" else None
    denominator = sum(row["denominator"] for row in secondary) if secondary_status == "confirmed" else 0
    rate = sum(row["numerator"] for row in secondary) * 100 / denominator if denominator else None
    limit = float(request["secondary_limit_pct"])
    comparison = COMPARATORS.get(request["secondary_operator"])
    return {
        "primary": {"name": request["objective"], "value": cost, "unit": "USD",
                    "status": "confirmed" if cost is not None else
                    "pending" if primary_status == "pending" else "unavailable"},
        "secondary": {"name": request["secondary_metric"], "value": rate, "unit": "percent",
                      "status": "confirmed" if rate is not None else
                      "pending" if secondary_status == "pending" else "unavailable",
                      "operator": request["secondary_operator"], "limit": limit,
                      "meets_limit": comparison(rate, limit) if comparison and rate is not None else None},
        "spend_usd": spend,
        "outcomes": count,
    }


def analyze_comparisons(request, evidence):
    deliveries = {row["delivery_id"]: row for row in evidence["deliveries"]}
    tests = defaultdict(lambda: defaultdict(list))
    for row in evidence["comparisons"]:
        tests[row["comparison_id"]][row["arm_id"]].append(row)

    comparisons = []
    for test_id, arms in tests.items():
        if len(arms) < 2 or any(
            record["delivery_id"] not in deliveries for records in arms.values() for record in records
        ):
            continue
        results = []
        for arm_id, records in arms.items():
            ids = [record["delivery_id"] for record in records]
            rows = [deliveries[delivery_id] for delivery_id in ids]
            dimension_fields = ("scope_id", "ad_id")
            comparable = len({tuple(row[field] for field in dimension_fields) for row in rows}) == 1
            if not comparable:
                break
            results.append({"arm_id": arm_id, "delivery_ids": ids, **measure(rows, request)})
        if len(results) != len(arms):
            continue

        findings = []
        for result in results:
            primary, secondary = result["primary"], result["secondary"]
            cost = f"${primary['value']:.2f} per qualifying outcome" if primary["value"] is not None else primary["status"]
            rate = f"{secondary['value']:.2f}%" if secondary["value"] is not None else secondary["status"]
            guardrail = {True: "passes", False: "fails", None: "cannot be verified"}[secondary["meets_limit"]]
            findings.append(f"{result['arm_id']}: {cost}, with {rate} for {secondary['name']}. The secondary limit {guardrail}.")
        records = [row for rows in arms.values() for row in rows]
        passing = [row for row in results if row["secondary"]["meets_limit"] is True and row["primary"]["value"] is not None]
        if passing:
            preferred = min(passing, key=lambda row: row["primary"]["value"])
            findings.append(f"{preferred['arm_id']} has the lowest confirmed cost among arms that pass the secondary limit.")
        comparisons.append({
            "status": "analyzed",
            "comparison_id": test_id,
            "arms": list(arms),
            "varied": list(dict.fromkeys(row["changed_element"] for row in records)),
            "held_fixed": list(dict.fromkeys(row["held_fixed"] for row in records)),
            "arm_results": results,
            "finding": " ".join(findings),
        })
    return comparisons


def plan(request, evidence):
    groups = defaultdict(list)
    for row in evidence["deliveries"]:
        groups[row["scope_id"], row["ad_id"]].append(row)

    budget = Decimal(request["budget_usd"])
    remaining = budget
    used_by_scope = defaultdict(Decimal)
    metrics = []
    candidates = []
    refs = {}
    for (scope, ad), rows in groups.items():
        result = measure(rows, request)
        metrics.append({"ad_variant_id": ad, "scope": {"scope_id": scope}, **result})
        for row in rows:
            refs[row["delivery_id"]] = "Delivery and historical spend."
            for report in (row["outcome"], row["secondary"]):
                if report:
                    refs[report["report_id"]] = f"Report available on {report['reported_on']}."
        cost = result["primary"]["value"]
        if evidence["brief"] and rows[0]["eligible"] and cost is not None and result["secondary"]["meets_limit"] is True:
            candidates.append((cost, scope, ad, rows[0]["scope_cap"]))

    allocations = []
    for cost, scope, ad, scope_cap in sorted(candidates):
        limits = [x for x in evidence["limits"] if (x["scope_id"], x["ad_id"]) == (scope, ad)]
        caps = [remaining]
        if scope_cap is not None:
            caps.append(Decimal(str(scope_cap)) - used_by_scope[scope])
        for limit in limits:
            refs[limit["limit_id"]] = limit["reason"]
            if limit["max_spend_usd"] is not None:
                caps.append(Decimal(str(limit["max_spend_usd"])))
            if limit["remaining_capacity"] is not None:
                caps.append(Decimal(str(cost)) * limit["remaining_capacity"])
        amount = min(caps).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
        if amount > 0:
            allocations.append({"ad_variant_id": ad, "scope": {"scope_id": scope}, "allocation_usd": float(amount)})
            remaining -= amount
            used_by_scope[scope] += amount

    comparisons = analyze_comparisons(request, evidence)
    for comparison in comparisons:
        refs[comparison["comparison_id"]] = "Recorded test design and deliveries by arm."
    return {
        "case_id": request["case_id"],
        "allocations_json": allocations,
        "unallocated_budget_usd": float(remaining),
        "decision_metrics_json": metrics,
        "creative_recommendations_json": [],
        "comparisons_json": comparisons,
        "evidence_refs_json": [{"source_id": source, "detail": detail} for source, detail in sorted(refs.items())],
        "rationale": (
            "Baseline funds eligible placements with confirmed cost per outcome and a confirmed passing secondary metric. "
            "Funds remain unallocated when evidence or spending limits prevent further allocation."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "dataset")
    parser.add_argument("--limit", type=int, default=1, help="Number of sample requests to run")
    parser.add_argument("--run-dir", type=Path, default=ROOT / "runs")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    briefs = {}
    for path in (args.dataset / "campaign_briefs").glob("*.md"):
        brief = path.read_text(encoding="utf-8")
        campaign = next(line.split("`")[1] for line in brief.splitlines() if "Campaign ID" in line)
        briefs[campaign] = {"source": path.name, "text": brief}
    connection = open_dataset(args.dataset)
    with (args.dataset / "sample_marketing_requests.csv").open(encoding="utf-8", newline="") as handle:
        requests = list(islice(csv.DictReader(handle), args.limit))
    records = []
    for request in requests:
        evidence = retrieve(connection, request, briefs)
        result = plan(request, evidence)
        records.append({"request": request, "evidence": evidence, "plan": result, "checks": evaluate(request, evidence, result)})
    connection.close()
    args.run_dir.mkdir(parents=True, exist_ok=True)
    target = args.run_dir / "sample.json"
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)
    print(f"Wrote {len(records)} sample cases to {target}. Model calls: 0.")


if __name__ == "__main__":
    main()
