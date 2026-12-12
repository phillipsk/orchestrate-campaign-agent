"""Re-evaluate a generated JSON run or archived JSONL traces against the original dataset."""

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.comparisons import completed_tests, creative_support, proposed_tests
from evaluation.content import creative_terms, media_coverage
from evaluation.decision import check_allocation, metric_key, number
from evaluation.sources import AuditDataset, benchmark_evidence, validate_references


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
        checks["evidence_at_cutoff"] = evidence_dates(request, evidence)
        checks["plan_coverage"] = (
            plan["case_id"] == request["case_id"] and bool(plan["rationale"].strip())
            and all(item["status"] in {"analyzed", "proposed"} for item in plan["comparisons_json"])
        )
        checks["citations"] = validate_references(request, evidence, plan)
        checks["benchmark_evidence"] = benchmark_evidence(request, evidence, plan)
        checks.update(check_allocation(request, source, evidence.get("creative_eligibility", {}), plan))
        checks["comparison_arms_match"] = completed_tests(request, source, plan["comparisons_json"])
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
        fields = ("name", "status", "operator", "limit", "meets_limit")
        for expected in reference:
            item = actual.get(metric_key(expected))
            if not item:
                return False
            for role in ("primary", "secondary"):
                a, b = item[role], expected[role]
                if any(a.get(field) != b.get(field) for field in fields):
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
        creative = "creative_recommendations_json"
        results[case_id] = {
            "sample_budget": number(actual["unallocated_budget_usd"]) == number(worked["unallocated_budget_usd"]),
            "sample_metrics": metrics(actual["decision_metrics_json"], worked["decision_metrics_json"]),
            "sample_allocations": allocations(actual["allocations_json"]) == allocations(worked["allocations_json"]),
            "sample_tests": comparisons(actual["comparisons_json"]) == comparisons(worked["comparisons_json"]),
            "sample_creative": bool(actual[creative]) == bool(worked[creative]),
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--worked-samples", action="store_true", help="Compare all samples to the worked plans")
    args = parser.parse_args()
    audit = AuditDataset(args.dataset)
    with args.run.open(encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle] if args.run.suffix == ".jsonl" else json.load(handle)
    worked = validate_samples(records, args.dataset) if args.worked_samples else {}
    passed = 0
    unique = set()
    for record in records:
        case_id = record["request"]["case_id"]
        checks = evaluate(record["request"], record["evidence"], record["plan"], audit)
        checks.update(worked.get(case_id, {}))
        checks["unique_request"] = case_id not in unique
        unique.add(case_id)
        failed = [name for name, result in checks.items() if not result]
        verdict = ", ".join(failed) if failed else "pass"
        print(f"{case_id}: {verdict}")
        passed += not failed
    print(f"{passed}/{len(records)} passed")
    return 0 if records and passed == len(records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
