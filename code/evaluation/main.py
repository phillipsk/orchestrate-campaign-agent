"""Re-evaluate a generated JSON run or archived JSONL traces against the original dataset."""

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.claims import check_claims
from evaluation.clearance import verify_clearance
from evaluation.comparisons import completed_tests, creative_support, proposed_tests
from evaluation.content import creative_terms, media_coverage
from evaluation.decision import check_allocation, metric_key, number
from evaluation.sources import AuditDataset, benchmark_evidence, validate_references
from trace_integrity import require_coverage, verify_shared_inputs


DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "dataset"


def evidence_dates(request, evidence):
    cutoff = request["as_of"]
    rows = evidence["deliveries"] + evidence.get("peer_deliveries", [])
    for row in rows:
        if row["delivery_date"] > cutoff:
            return False
        reports = [row[key] for key in ("outcome", "secondary") if row[key]]
        for key in ("outcome_reports", "secondary_reports", "segments"):
            reports.extend(row.get(key, []))
        if any(item["reported_on"] > cutoff for item in reports):
            return False
    return all(item["reported_on"] <= cutoff for item in evidence["comparisons"]) and all(
        max(item["reported_on"], item["effective_on"]) <= cutoff for item in evidence["limits"]
    )


def evaluate(request, evidence, plan, dataset=None):
    """Use a shared AuditDataset on batch runs. Missing or malformed inputs fail explicitly."""
    audit = dataset if isinstance(dataset, AuditDataset) else AuditDataset(dataset or DEFAULT_DATASET)
    checks = {}
    try:
        source = audit.case(request)
        checks["source_records"] = audit.verify(request, evidence, source)
        checks["placement_clearance"] = verify_clearance(request, source, evidence, plan)
        checks["evidence_at_cutoff"] = evidence_dates(request, evidence)
        checks["plan_coverage"] = (
            plan["case_id"] == request["case_id"] and bool(plan["rationale"].strip())
            and all(item["status"] in {"analyzed", "proposed"} for item in plan["comparisons_json"])
        )
        checks["citations"] = validate_references(request, evidence, plan)
        checks["benchmark_evidence"] = benchmark_evidence(request, evidence, plan)
        checks.update(check_allocation(request, source, evidence.get("creative_eligibility", {}), plan))
        checks["comparison_arms_match"] = completed_tests(request, source, plan["comparisons_json"])
        checks.update(check_claims(request, source, evidence, plan))
        checks["required_media"] = media_coverage(request, evidence, plan)
        checks["creative_evidence"] = creative_support(request, evidence, plan)
        checks["creative_terms"] = creative_terms(request, evidence, plan)
        checks["proposed_test_feasibility"] = proposed_tests(request, source, plan)
    except (KeyError, TypeError, AttributeError, ValueError, ArithmeticError, IndexError):
        checks["valid_schema_and_terms"] = False
    return checks


def validate_samples(records, dataset):
    """Compare worked examples only in evaluation. The planner never receives reference outputs."""
    with (Path(dataset) / "sample_output.csv").open(encoding="utf-8", newline="") as handle:
        expected = {row["case_id"]: row for row in csv.DictReader(handle)}

    def allocations(items):
        return {metric_key(item): number(item["allocation_usd"]) for item in items}

    def comparisons(items):
        return Counter((item["status"], item["comparison_id"]) for item in items)

    def metrics(items, reference):
        # Worked plans round values to two decimals and may omit irrelevant placements.
        actual = {metric_key(item): item for item in items}
        fields = ("name", "unit", "status", "operator", "limit", "meets_limit", "numerator", "denominator")
        for expected in reference:
            item = actual.get(metric_key(expected))
            if not item or not expected.keys() <= item.keys():
                return False
            if any(item[field] != expected[field] for field in ("spend_usd", "qualifying_outcomes")
                   if field in expected):
                return False
            for role in ("primary", "secondary"):
                a, b = item[role], expected[role]
                if not b.keys() <= a.keys() or any(a[field] != b[field] for field in fields if field in b):
                    return False
                if a["value"] is None or b["value"] is None:
                    if a["value"] != b["value"]:
                        return False
                elif abs(number(a["value"]) - number(b["value"])) > number("0.005"):
                    return False
        return True

    coverage = [row["request"]["case_id"] for row in records]
    if len(coverage) != len(expected) or set(coverage) != expected.keys():
        raise ValueError("Worked validation requires one run of every sample request")
    results = {}
    for row in records:
        case_id = row["request"]["case_id"]
        actual = row["plan"]
        worked = {key: json.loads(value) if key.endswith("_json") else value
                  for key, value in expected[case_id].items()}
        edits = actual["creative_recommendations_json"]
        examples = worked["creative_recommendations_json"]
        tests = actual["comparisons_json"]
        reference_tests = worked["comparisons_json"]
        # Match the role and applicable fields, not the prose or an arbitrary ordering.
        fits = all(any(
            candidate["status"] == test["status"] and candidate["comparison_id"] == test["comparison_id"]
            and test.keys() <= candidate.keys()
            and all(candidate[k] == test[k] for k in (
                "estimated_cost_usd", "available_for_test_usd", "fits_budget", "fits_deadline"
            ) if k in test)
            for candidate in tests
        ) for test in reference_tests)
        results[case_id] = {
            "sample_schema": all(
                all(any(example.keys() <= item.keys() for item in actual[key]) for example in worked[key])
                for key in worked if key.endswith("_json")
            ),
            "sample_budget": number(actual["unallocated_budget_usd"]) == number(worked["unallocated_budget_usd"]),
            "sample_metrics": metrics(actual["decision_metrics_json"], worked["decision_metrics_json"]),
            "sample_allocations": allocations(actual["allocations_json"]) == allocations(worked["allocations_json"]),
            "sample_tests": fits and comparisons(tests) == comparisons(reference_tests),
            "sample_creative": len(edits) == len(examples) and all(any(
                item["ad_variant_id"] == example["ad_variant_id"] and example.keys() <= item.keys()
                for item in edits
            ) for example in examples),
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--worked-samples", action="store_true", help="Compare all samples to the worked plans")
    modes.add_argument("--subset", action="store_true", help="Check only the supplied scored cases for diagnosis")
    args = parser.parse_args()
    audit = AuditDataset(args.dataset)
    with args.run.open(encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle] if args.run.suffix == ".jsonl" else json.load(handle)
    filename = "sample_marketing_requests.csv" if args.worked_samples else "marketing_requests.csv"
    with (args.dataset / filename).open(encoding="utf-8", newline="") as handle:
        expected = {request["case_id"] for request in csv.DictReader(handle)}
    try:
        require_coverage(records, expected, subset=args.subset)
        verify_shared_inputs(records)
    except (KeyError, TypeError, ValueError) as error:
        print(f"Invalid trace. {error}", file=sys.stderr)
        return 1
    if args.subset:
        print(f"Diagnostic subset of {len(records)} out of {len(expected)} scored requests")
    worked = validate_samples(records, args.dataset) if args.worked_samples else {}
    passed = 0
    for record in records:
        case_id = record["request"]["case_id"]
        checks = evaluate(record["request"], record["evidence"], record["plan"], audit)
        checks.update(worked.get(case_id, {}))
        failed = [name for name, result in checks.items() if not result]
        verdict = ", ".join(failed) if failed else "pass"
        print(f"{case_id}: {verdict}")
        passed += not failed
    print(f"{passed}/{len(records)} passed")
    return 0 if records and passed == len(records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
