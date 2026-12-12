"""Check sample plans against the retrieved source records."""

import argparse
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


def money(value):
    return Decimal(str(value))


def evaluate(request, evidence, plan):
    cutoff = request["as_of"]
    budget = money(request["budget_usd"])
    allocations = plan["allocations_json"]
    remaining = money(plan["unallocated_budget_usd"])
    spent = sum(money(item["allocation_usd"]) for item in allocations)
    deliveries = evidence["deliveries"]
    reports = [row[key] for row in deliveries for key in ("outcome", "secondary") if row[key]]
    dated_records = reports + evidence["comparisons"] + evidence["limits"]
    eligible_pairs = defaultdict(list)
    for row in deliveries:
        if row["eligible"] and row["delivery_date"] <= cutoff:
            eligible_pairs[row["scope_id"], row["ad_id"]].append(row)

    checks = {
        "budget_reconciles": remaining >= 0 and spent + remaining == budget,
        "evidence_at_cutoff": all(row["delivery_date"] <= cutoff for row in deliveries)
        and all(row["reported_on"] <= cutoff for row in dated_records)
        and all(row["effective_on"] <= cutoff for row in evidence["limits"]),
        "eligible_placements": True,
        "confirmed_outcomes": True,
        "secondary_limit": True,
        "scope_and_ad_caps": True,
    }
    by_scope = defaultdict(Decimal)
    by_pair = defaultdict(Decimal)
    for item in allocations:
        scope = item["scope"]["scope_id"]
        amount = money(item["allocation_usd"])
        by_scope[scope] += amount
        by_pair[scope, item["ad_variant_id"]] += amount
        checks["budget_reconciles"] &= amount > 0

    limit_pct = money(request["secondary_limit_pct"])
    for (scope, ad), amount in by_pair.items():
        rows = eligible_pairs.get((scope, ad))
        if not rows:
            checks["eligible_placements"] = False
            continue
        if rows[0]["scope_cap"] is not None:
            checks["scope_and_ad_caps"] &= by_scope[scope] <= money(rows[0]["scope_cap"])

        outcomes = [row["outcome"] for row in rows]
        confirmed = all(r and r["count"] is not None for r in outcomes)
        count = sum(r["count"] for r in outcomes) if confirmed else 0
        checks["confirmed_outcomes"] &= count > 0
        secondary = [row["secondary"] for row in rows]
        available = all(row and row["numerator"] is not None for row in secondary)
        denominator = sum(row["denominator"] for row in secondary) if available else 0
        if denominator <= 0:
            checks["secondary_limit"] = False
        else:
            events = sum(row["numerator"] for row in secondary)
            measured = Decimal(events * 100)
            threshold = limit_pct * denominator
            checks["secondary_limit"] &= {
                "<=": measured <= threshold, ">=": measured >= threshold,
                "<": measured < threshold, ">": measured > threshold,
            }.get(request["secondary_operator"], False)

        for limit in evidence["limits"]:
            if (limit["scope_id"], limit["ad_id"]) != (scope, ad):
                continue
            if limit["max_spend_usd"] is not None:
                checks["scope_and_ad_caps"] &= amount <= money(limit["max_spend_usd"])
            if limit["remaining_capacity"] is not None:
                historical_spend = sum(money(row["spend_usd"]) for row in rows)
                checks["scope_and_ad_caps"] &= count > 0 and amount * count <= historical_spend * limit["remaining_capacity"]
    test_arms = defaultdict(set)
    for row in evidence["comparisons"]:
        test_arms[row["comparison_id"], row["arm_id"]].add(row["delivery_id"])
    checks["comparison_arms_match"] = all(
        {arm["arm_id"]: set(arm["delivery_ids"]) for arm in comparison["arm_results"]}
        == {arm_id: ids for (test_id, arm_id), ids in test_arms.items()
            if test_id == comparison["comparison_id"]}
        and len(comparison["arm_results"]) >= 2
        for comparison in plan["comparisons_json"] if comparison["status"] == "analyzed"
    )
    checks["creative_evidence"] = all(
        any(
            row["ad_id"] == recommendation["ad_variant_id"]
            and (
                recommendation["reference"] == row["ad_copy"]
                or (
                    row["media_path"] in evidence.get("media", {})
                    and recommendation["reference"].startswith(row["media_path"])
                )
            )
            for row in deliveries
        )
        for recommendation in plan["creative_recommendations_json"]
    )
    checks["proposed_test_budget"] = all(
        money(test["available_for_test_usd"]) == remaining
        and (
            "estimated_cost_usd" not in test
            or test["fits_budget"] == (money(test["estimated_cost_usd"]) <= remaining)
        )
        for test in plan["comparisons_json"] if test["status"] == "proposed"
    )
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    records = json.loads(args.run.read_text(encoding="utf-8"))
    passed = 0
    for record in records:
        checks = evaluate(record["request"], record["evidence"], record["plan"])
        failed = [name for name, result in checks.items() if not result]
        verdict = ", ".join(failed) if failed else "pass"
        print(f"{record['request']['case_id']}: {verdict}")
        passed += not failed
    print(f"{passed}/{len(records)} passed")
    return 0 if records and passed == len(records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
