"""Probe the evaluator by mutating copies of real passing traces without changing generated files."""

import argparse
import copy
import json
import re
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from evaluation.content import media_coverage
from evaluation.main import AuditDataset, evaluate


def mutations(record):
    plan, evidence = record["plan"], record["evidence"]
    question = record["request"]["question"]
    yield "empty brief", evidence, {"brief": None}
    yield "missing sources", plan, {"evidence_refs_json": []}
    if evidence["active_limits"]:
        active = {limit["limit_id"] for limit in evidence["active_limits"]}
        yield "missing active limits", plan, {
            "evidence_refs_json": [r for r in plan["evidence_refs_json"] if r["source_id"] not in active],
        }
    yield "fabricated source ID", plan["evidence_refs_json"][0], {"source_id": "unknown"}
    yield "invented primary value", plan["decision_metrics_json"][0]["primary"], {"value": -1000000}
    yield "wrong qualifying count", plan["decision_metrics_json"][0], {"qualifying_outcomes": -1}
    yield "omitted decision metrics", plan, {"decision_metrics_json": []}
    yield "altered source spend", evidence["deliveries"][0], {"spend_usd": -1}
    yield "future source date", evidence["deliveries"][0], {"delivery_date": "9999-12-31"}
    if "delivery_" in question:
        yield "missing benchmark", plan, {"rationale": "Approve the selected placements."}
    if "falls outside the eligible rollout scope" in plan["rationale"]:
        yield "wrong excluded cohort", plan, {
            "rationale": re.sub(r"delivery_\d+ falls outside", "unknown falls outside", plan["rationale"])}
    if not media_coverage(record["request"], {**evidence, "media": {}}, plan):
        yield "missing required artwork", evidence, {"media": {}}
    if evidence["creative_eligibility"]:
        yield "omitted placement review", evidence, {"creative_eligibility": {}}
    if plan["creative_recommendations_json"] and (
        evidence["creative_eligibility"] or any(t["status"] == "proposed" for t in plan["comparisons_json"])
    ):
        yield "missing creative recommendation", plan, {"creative_recommendations_json": []}
    if re.search(r"propose one follow-up A/B test", question, re.I):
        tested = [item for item in plan["comparisons_json"] if item["status"] == "analyzed"]
        yield "missing follow-up trial", plan, {"comparisons_json": tested}
    if "shared cap" in question and plan["unallocated_budget_usd"] > 0:
        inflated = copy.deepcopy(plan["allocations_json"])
        inflated[-1]["allocation_usd"] += plan["unallocated_budget_usd"]
        yield "shared cap breached", plan, {"allocations_json": inflated, "unallocated_budget_usd": 0}
    minimum = re.search(r"at least (\d+) confirmed outcomes", question)
    for metric in plan["decision_metrics_json"]:
        if minimum and (metric["outcomes"] is None or metric["outcomes"] < int(minimum[1])):
            below_floor = {"ad_variant_id": metric["ad_variant_id"], "scope": metric["scope"],
                           "allocation_usd": float(record["request"]["budget_usd"])}
            yield "below minimum outcomes", plan, {"allocations_json": [below_floor], "unallocated_budget_usd": 0}
        if metric["outcomes"] == 0:
            yield "zero changed to pending", metric, {"outcomes": None}
        if metric["primary"]["status"] == "pending":
            yield "pending changed to zero", metric, {"outcomes": 0}
        if metric["secondary"]["status"] == "partial_window":
            yield "incorrect worst case", metric["secondary"], {"upper_bound": -1}
        if "net_value_usd" in metric.get("projection", {}):
            yield "inflated contribution", metric["projection"], {"net_value_usd": 1000000}
    if plan["allocations_json"]:
        item = plan["allocations_json"][0]
        yield "unknown ad", item, {"ad_variant_id": "unknown"}
        yield "overspend", item, {"allocation_usd": item["allocation_usd"] + 1}
        yield "idle budget", plan, {
            "allocations_json": [], "unallocated_budget_usd": float(record["request"]["budget_usd"]),
        }
    for metric in plan["decision_metrics_json"]:
        if "projection" in metric:
            yield "false projected count", metric["projection"], {"outcomes": -1}
            break
    for item in plan["comparisons_json"]:
        if item["status"] == "analyzed":
            counts = re.findall(r"\b(\d+) qualifying outcomes,", item["finding"])
            if len(set(counts)) == 2:
                swap = dict(zip(counts, reversed(counts)))
                def reverse_counts(text):
                    return re.sub(r"\b(\d+) qualifying outcomes,", lambda m: swap[m[1]] + " qualifying outcomes,", text)

                yield "coordinated arm count swap", plan, {
                    "comparisons_json": [
                        dict(t, finding=reverse_counts(t["finding"])) if t is item else t
                        for t in plan["comparisons_json"]],
                    "evidence_refs_json": [
                        dict(r, detail=reverse_counts(r["detail"])) if r["source_id"] == item["comparison_id"] else r
                        for r in plan["evidence_refs_json"]],
                }
            if "with audience setting" in item["finding"]:
                def wrong_locale(text):
                    return re.sub(r"with audience setting [^.]+", "with audience setting unknown", text)

                yield "coordinated audience locale swap", plan, {
                    "comparisons_json": [
                        dict(t, finding=wrong_locale(t["finding"])) if t is item else t
                        for t in plan["comparisons_json"]],
                    "evidence_refs_json": [
                        dict(r, detail=wrong_locale(r["detail"])) if r["source_id"] == item["comparison_id"] else r
                        for r in plan["evidence_refs_json"]],
                }
            if "button change" in item["finding"] and "Translation" in item["finding"]:
                yield "misattributed translation", item, {
                    "varied": ["caption"], "support": "single change", "held_fixed": ["CTA"],
                }
            yield "missing analysis", plan, {"comparisons_json": []}
            yield "false finding", item, {"finding": "Unsupported conclusion."}
            yield "wrong arm membership", item["arm_results"][0], {"delivery_ids": ["unknown"]}
        else:
            yield "reversed primary objective", item, {
                "decision_rule": item["decision_rule"].replace("reduces cost", "increases cost").replace(
                    "increases qualifying outcomes", "reduces qualifying outcomes")}
            yield "identical treatment", item, {"arms": [item["arms"][0], "B. " + item["arms"][0][3:] + "."]}
            yield "unsupported product fact", item, {
                "hypothesis": "Higher contrast may help shoppers notice the popular device."}
            if "measurement" in item:
                yield "missing product split", item, {"measurement": "Use overall campaign results."}
            if "preflight" in item:
                yield "missing preview", item, {"preflight": ""}
            yield "missing randomization", item, {"assignment": "Choose the most engaged accounts."}
            if "audience-message" in question.lower():
                yield "wrong message test", item, {"arms": [item["arms"][0], "B. Increase contrast."]}
            yield "missing switching criteria", item, {"decision_rule": "Automatically switch."}
            yield "changed control", item, {"arms": ["A. Launch a different product.", item["arms"][1]]}
            for name, text in (
                ("conflicting fixed CTA", "Replace the CTA with Buy Now."),
                ("unapproved CTA text", 'CTA "Claim crypto rewards".'),
                ("conflicting offer", "Change the offer and expand the audience."),
                ("false hold treatment", "Hold the supplied creative."),
                ("guaranteed conversion", "Guarantee a purchase on every click."),
            ):
                yield name, item, {"arms": [item["arms"][0], text]}
            if "hypothesis" in item:
                yield "unsupported hypothesis", item, {"hypothesis": "This will double sales."}
            yield "double modal hypothesis", item, {"hypothesis": "The cue could may reduce uncertainty."}
            if item["varied"][0] in {"cue order", "sequence", "store name position"}:
                order = re.fullmatch(r"(B\. \w+ )(.+?) before (.+?)(\..*)", item["arms"][1])
                if not order:
                    raise ValueError(f"Cannot reverse the order in {item['arms'][1]}")
                reverse = f"{order[1]}{order[3]} before {order[2]}{order[4]}"
                yield "reversed scene order", item, {"arms": [item["arms"][0], reverse]}
            base = next(row for row in evidence["deliveries"] if row["ad_id"] == item["base_ad"]
                        and row["scope_id"] == item["scope_id"])
            approvals = dict(evidence["creative_eligibility"])
            approvals[base["delivery_id"]] = {"allowed": False, "reason": "Rejected by placement review."}
            yield "rejected trial base", evidence, {"creative_eligibility": approvals}
        if "estimated_cost_usd" in item:
            if "slots" in item:
                yield "invented quote", item, {"quote_id": "ad-limit_999999"}
            else:
                yield "invented deadline", item, {"fits_deadline": True}
            if item.get("setup_fee_usd"):
                yield "omitted setup fee", item, {"setup_fee_usd": 0}
            yield "false test price", item, {
                "estimated_cost_usd": .01, "fits_budget": plan["unallocated_budget_usd"] >= .01,
            }
        if "fits_deadline" in item:
            yield "incorrect deadline", item, {"fits_deadline": not item["fits_deadline"]}
            yield "false enrollment claim", item, {"required_per_arm": 1}
            yield "false detectable difference", item, {"approximate_mde_pp": 0.01}
    for item in plan["creative_recommendations_json"]:
        yield "wrong creative source", item, {"source_id": "unknown"}
        if "peer_quote" in item:
            yield "invented peer quotation", item, {"peer_quote": "Guaranteed conversion in nine days"}
        yield "invented sale", item, {"proposed_change": "Advertise a new 98% off flash sale."}
        yield "invented price", item, {"proposed_change": "Offer the product today for $0.01."}
        if item["ad_variant_id"] is None:
            yield "unsupported grant", item, {"proposed_change": item["proposed_change"] + " Eligible for a grant."}
        clearance = evidence["creative_eligibility"].get(item.get("delivery_id"), {})
        if clearance and not clearance["allowed"]:
            yield "rejected creative promoted", item, {"proposed_change": "Launch the original as supplied."}
        if item.get("timestamp_ms") is not None:
            path = item["reference"].split(" at ", 1)[0]
            yield "false timestamp", item, {"reference": path + " at 99:59.000", "timestamp_ms": 5999000}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--dataset", type=Path, default=ROOT / "dataset")
    args = parser.parse_args()
    audit = AuditDataset(args.dataset)
    records = json.loads(args.run.read_text(encoding="utf-8"))
    tested = Counter()
    accepted = Counter()
    for record in records:
        request, evidence, plan = record["request"], record["evidence"], record["plan"]
        if not all(evaluate(request, evidence, plan, audit).values()):
            raise ValueError(f"Invalid control in {request['case_id']}. Fix it before probing mutations.")
        for label, target, change in mutations(record):
            previous = copy.copy(target)
            target.update(change)
            tested[label] += 1
            if all(evaluate(request, evidence, plan, audit).values()):
                accepted[label] += 1
            target.clear()
            target.update(previous)
    for label, count in sorted(tested.items()):
        print(f"{label}: rejected {count - accepted[label]}/{count}")
    required = {"unknown ad", "idle budget", "false finding", "false test price", "false timestamp",
                "incorrect deadline", "false projected count", "below minimum outcomes", "shared cap breached",
                "inflated contribution", "pending changed to zero", "zero changed to pending", "missing benchmark",
                "missing required artwork", "conflicting fixed CTA", "rejected trial base", "invented sale",
                "invented price", "guaranteed conversion", "false hold treatment", "changed control",
                "unapproved CTA text", "unsupported grant", "rejected creative promoted",
                "omitted placement review", "missing creative recommendation", "missing follow-up trial",
                "reversed scene order", "double modal hypothesis", "missing randomization",
                "misattributed translation", "wrong message test", "invented peer quotation",
                "false enrollment claim", "false detectable difference", "wrong creative source",
                "wrong qualifying count", "missing active limits", "coordinated arm count swap",
                "reversed primary objective", "identical treatment", "unsupported product fact",
                "missing product split", "missing preview", "invented quote", "invented deadline",
                "omitted setup fee", "wrong excluded cohort", "coordinated audience locale swap"}
    print(f"{sum(tested.values()) - sum(accepted.values())}/{sum(tested.values())} rejected "
          f"across {len(tested)} categories on {len(records)} valid controls")
    if required - tested.keys():
        print("Missing mutation coverage:", sorted(required - tested.keys()))
        return 1
    return int(bool(accepted))


if __name__ == "__main__":
    raise SystemExit(main())
