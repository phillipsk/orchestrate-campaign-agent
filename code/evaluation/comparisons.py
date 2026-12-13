"""Verify arm coverage, creative sources and test feasibility against original terms."""

import calendar
import re
from datetime import date, datetime, timedelta
from math import ceil
from pathlib import Path

from comparisons import describe_changes, render_finding, short
from trials import trial_conclusion

from .decision import facts, metrics_match, number, same_number
from .sources import grouped, latest_limits


def completed_tests(request, source, comparisons):
    tests = grouped(source["comparisons"], "comparison_id")
    deliveries = {x["delivery_id"]: x for x in source["deliveries"]}
    analyses = [item for item in comparisons if item["status"] == "analyzed"]
    if len(analyses) != len(tests) or {x["comparison_id"] for x in analyses} != set(tests):
        return False
    for test in analyses:
        arms = grouped(tests[test["comparison_id"]], "arm_id")
        observed = {item["arm_id"]: item for item in test["arm_results"]}
        if set(arms) != set(observed) or test["arms"] != list(observed) or len(arms) < 2:
            return False
        if not test["varied"] or not test["held_fixed"] or len(observed) != len(test["arm_results"]):
            return False
        records = [r for arm in observed for r in arms[arm]]
        delivered = [deliveries[d["delivery_id"]] for d in records]
        design = " ".join(r["changed_element"].lower() for r in records)
        varied, fixed = describe_changes(delivered, design, records)
        fixed.extend(dict.fromkeys(short(r["held_fixed"].split(". ")[0], 200) for r in records))
        if varied != test["varied"] or fixed != test["held_fixed"]:
            return False
        button_changed = len({d["cta"] for d in delivered}) > 1
        if button_changed and "CTA" in test["held_fixed"]:
            return False
        # A documented translation can use a single script. Check the declared
        # direction and served locale independently of the planner's label.
        directions = {s.title().replace(" To ", " to ") for s in
                      re.findall(r"\bad copy language from (\w+ to \w+)\b", design)}
        scripts = {bool(re.search(r"[\u0900-\u097f\u0c00-\u0c7f]", d["ad_copy"] or "")) for d in delivered}
        if directions or len(scripts) == 2:
            if directions and (len(directions) != 1 or
                               f"caption language ({next(iter(directions))})" not in test["varied"]):
                return False
            settings = ", ".join(dict.fromkeys(d["language"] or "unreported" for d in delivered))
            if f"with audience setting {settings}." not in test["finding"]:
                return False
            if button_changed != ("button change" in test["finding"]):
                return False
            if button_changed:
                if test.get("support") != "whole ad":
                    return False
            elif test.get("support") == "single change" and "translation" not in test["finding"]:
                return False
        qualified = {}
        uncertain = False
        for arm, entries in arms.items():
            result = observed[arm]
            ids = sorted(x["delivery_id"] for x in entries)
            if sorted(result["delivery_ids"]) != ids or arm not in test["finding"]:
                return False
            strata = result.get("strata") or [result]
            if sorted(key for group in strata for key in group["delivery_ids"]) != ids:
                return False
            if result["pooled"] is not (len(ids) > 1 and len(strata) == 1):
                return False
            if "strata" in result:
                if len(strata) != len(ids) or len(ids) < 2 or result["outcomes"] is not None:
                    return False
                if not same_number(result["spend_usd"], sum(number(deliveries[i]["spend_usd"]) for i in ids)):
                    return False
                if any(result[name]["value"] is not None for name in ("primary", "secondary")):
                    return False
                uncertain = True
            for item in strata:
                rows = [deliveries[key] for key in item["delivery_ids"]]
                if len({(row["scope_id"], row["ad_id"]) for row in rows}) != 1:
                    return False
                truth = facts(request, rows)
                if not metrics_match(request, item, truth):
                    return False
                if any(k in item["secondary"] and k not in truth["secondary"][3]
                       for k in ("lower_bound", "upper_bound")):
                    return False
                if truth["primary"] is None or truth["secondary"][2] is None:
                    uncertain = True
                elif truth["secondary"][2]:
                    qualified[arm] = truth["primary"]
        winners = re.findall(r"\b(arm_\d+) leads\b", test["finding"])
        if uncertain or not qualified:
            if winners:
                return False
        else:
            best = min if request["objective"] == "cost_per_outcome" else max
            if len(winners) != 1 or qualified.get(winners[0]) != best(qualified.values()):
                return False
        if len(test["varied"]) > 1 and test.get("support") == "single change":
            return False
        # Bind each claim to its own verified arm or stratum, including the
        # verdict, delta and interval. A second copy in a citation is no oracle.
        # The separate attribution check verifies support and actual rollout.
        support, finding = render_finding(request, records, delivered, varied, test["arm_results"])
        if test.get("support") != support or not test["finding"].startswith(finding):
            return False
        suffix = test["finding"][len(finding):]
        if (suffix and suffix != " Neither tested variant receives rollout funding here."
                and not re.fullmatch(r" The current rollout uses \w+(?:, \w+)*\.", suffix)):
            return False
    return True


def supported_reference(item, row, media):
    reference = item["reference"]
    if row["delivery_id"] != item.get("delivery_id", row["delivery_id"]):
        return False
    if row["ad_id"] != item["ad_variant_id"] and row["ad_source"] != "peer":
        return False
    if not reference.startswith("media/"):
        copy = (row["ad_copy"] or "").strip()
        cta = row["cta"] or ""
        return bool((copy and (copy in reference or reference in copy)) or (cta and cta in reference))
    path = next((p for p in row["media_path"].splitlines() if reference.startswith(p)), None)
    if not path or not media.get(path):
        return False
    observations = media[path]
    if Path(path).suffix.lower() == ".mp4":
        timestamp = re.search(r" at (\d+):(\d{2}(?:\.\d+)?)", reference)
        if not timestamp or float(timestamp[2]) >= 60:
            return False
        ms = int(60000 * int(timestamp[1]) + round(float(timestamp[2]) * 1000))
        if item.get("timestamp_ms", ms) != ms:
            return False
        segments = row.get("segments", [])
        if segments and not any(r["segment_start_ms"] <= ms < r["segment_end_ms"] for r in segments):
            return False
        observations = [frame for frame in observations
                        if frame["seconds"] is not None and round(1000 * frame["seconds"]) == ms]
    if not observations:
        return False
    description = reference[len(path):].casefold()
    for frame in observations:
        tokens = [text[:90] for text in frame["text"]]
        tokens.extend(label.replace("_", " ") for label in frame["labels"])
        if frame.get("faces"):
            tokens.append(f"detected faces {frame['faces']}")
        tokens.extend(f"{k} {v:.0%}" for k, v in frame.get("colors", {}).items() if v >= .1)
        if any(text.strip() and text.casefold() in description for text in tokens):
            return True
    return False


def creative_support(request, evidence, plan):
    suggestions = plan["creative_recommendations_json"]
    for item in suggestions:
        if "peer_quote" in item or "peer_delivery_id" in item:
            peer = next((r for r in evidence["peer_deliveries"]
                         if r["delivery_id"] == item["peer_delivery_id"]), None)
            quote = item["peer_quote"]
            if not peer or not quote.strip() or quote not in item["peer_inspiration"]:
                return False
            spans = [peer["ad_copy"] or ""] + [
                " ".join(frame["text"]) for path in peer["media_path"].splitlines()
                for frame in evidence["media"].get(path, [])
            ]
            if not any(quote in text for text in spans):
                return False
        if "source_id" in item and (not item.get("reason", "").strip() or not any(
            ref["source_id"] == item["source_id"] and ref["detail"] == item["reference"]
            for ref in plan["evidence_refs_json"]
        )):
            return False
    rows = evidence["deliveries"] + evidence.get("peer_deliveries", [])
    funded = {(x["scope"]["scope_id"], x["ad_variant_id"]) for x in plan["allocations_json"]}
    for row in rows:
        if (row["scope_id"], row["ad_id"]) not in funded:
            continue
        clearance = evidence.get("creative_eligibility", {}).get(row["delivery_id"])
        if clearance:
            claim = {**clearance, "ad_variant_id": row["ad_id"], "delivery_id": row["delivery_id"]}
            if not clearance["allowed"] or not supported_reference(claim, row, evidence["media"]):
                return False
    client_ads = {row["ad_id"] for row in evidence["deliveries"]}
    if not suggestions:
        if evidence.get("creative_eligibility") or any(t["status"] == "proposed" for t in plan["comparisons_json"]):
            return False
        if re.search(
            r"cite the detail|placement approval requires|what exactly should we keep visible|"
            r"opening edit|opening-shot test|give its timestamp|brief for (?:one|a) new|cite the specific timestamp",
            request["question"], re.I,
        ):
            return False
    return all(
        (item["ad_variant_id"] is None or item["ad_variant_id"] in client_ads)
        and item["reference"].strip() and item["element"].strip() and item["proposed_change"].strip()
        and any(supported_reference(item, row, evidence.get("media", {})) for row in rows)
        for item in suggestions
    )


def price_components(text):
    """Read the signed media floor and account for exactly one setup payment."""
    arm = re.search(r"\$(\d+(?:\.\d+)?)(?: of media)?(?: per arm| for each arm|-per-arm)", text, re.I)
    if not arm:
        return None
    media, fee = number(arm[1]), number(0)
    labels = list(re.finditer(r"\bsetup(?: fee| charge)?\b", text, re.I))
    if labels:
        label = labels[0]
        before, after = text[:label.start()], text[label.end():]
        prices = [p[1] for p in (re.search(r"\$(\d+(?:\.\d+)?) (?:one[ -]time )?$", before, re.I),
                                 re.match(r" (?:of|is) \$(\d+(?:\.\d+)?)", after, re.I)) if p]
        if len(labels) != 1 or len(prices) + bool(re.search(r"\bno $", before, re.I)) != 1:
            raise ValueError("Missing or ambiguous setup amount")
        if prices:
            fee = number(prices[0])
    return {"media_per_arm_usd": media, "setup_fee_usd": fee, "estimated_cost_usd": 2 * media + fee}


def test_cost(text):
    components = price_components(text)
    return components["estimated_cost_usd"] if components else None


def calendar_date(text, year, cutoff=None, *, start=False):
    months = "|".join(calendar.month_name[1:])
    pattern = rf"\b(?:\d{{4}}-\d{{2}}-\d{{2}}|(?:{months}) \d{{1,2}})\b"
    dates = list(re.finditer(pattern, text, re.I))
    # Require a scheduling role even for a single date in the contract.
    before = (r"\b(?:start|starts|begins?|test slot is)(?: on)?\s+$" if start else
              r"\b(?:result by|reports? by|settles? by|readout by|review is on|deadline is)\s+$")
    dates = [d for d in dates if re.search(before, text[:d.start()], re.I) or
             (not start and re.match(r"\s+(?:result deadline|readout|review)\b", text[d.end():], re.I))]
    if start:
        uncertain = r"(?:\b(?:not|never|cannot|might|may|could)|n['’]t)\s+" + before
        dates = [d for d in dates if not re.search(uncertain, text[:d.start()], re.I)]
    if not dates:
        return None
    if len(dates) > 1:
        raise ValueError("Ambiguous scheduling date")
    match = dates[0]
    if "-" in match[0]:
        return date.fromisoformat(match[0])
    parsed = datetime.strptime(f"{match[0]} {year}", "%B %d %Y").date()
    if cutoff and (cutoff - parsed).days > 180:
        parsed = parsed.replace(year=parsed.year + 1)
    return parsed


PRICE_FIELDS = {"estimated_cost_usd", "setup_fee_usd", "media_per_arm_usd"}
SCHEDULE_FIELDS = {
    "name", "start_date", "result_date", "delivery_days", "review_days", "deadline",
    "required_per_arm", "daily_per_arm", "available_per_arm", "approximate_mde_pp",
    "fits_deadline", "fits_inventory", "feasible",
}


def matches_quote(item, expected):
    fields = PRICE_FIELDS | SCHEDULE_FIELDS | {"fits_budget"}
    if fields.intersection(item) != set(expected):
        return False
    for key, value in expected.items():
        if key in PRICE_FIELDS:
            if not same_number(item[key], value):
                return False
        elif item[key] != value or (isinstance(value, bool) and item[key] is not value):
            return False
    return True


def validate_schedule(test, request, terms, remaining):
    """Rebuild each quoted slot independently, including sample supply and full delivery days."""
    year = request["as_of"][:4]
    today = date.fromisoformat(request["as_of"])
    signed = calendar_date(terms, year, today, start=True)
    start = max(today, signed) if signed else None
    deadline = calendar_date(request["question"], year, today)
    delay = re.search(r"(?:allow|Allow) (\d+|one|two|three) (?:more )?days? after delivery", terms)
    if not delay:
        return False
    review = int(delay[1]) if delay[1].isdigit() else {"one": 1, "two": 2, "three": 3}[delay[1]]
    quoted = re.findall(r"(\w+) costs \$(\d+(?:\.\d+)?) total, ([^.]+)", terms)
    components = price_components(terms) if not quoted else None
    if not quoted and components:
        quoted = [("Quoted placement", components["estimated_cost_usd"], terms)]
    slots = test.get("slots", [])
    if not quoted or len(slots) != len(quoted) or len({x["name"] for x in slots}) != len(quoted):
        return False
    options = []
    for name, price, description in quoted:
        minimum = re.search(r"(?:needs|book|takes) (\d+)", description)
        supply = re.search(r"(\d+) (?:approved unique users per arm in total|available per arm)", description)
        throughput = re.search(r"(\d+) (?:assigned )?per arm (?:each|per) day", description)
        if not (minimum and supply and throughput):
            return False
        required, available, daily = int(minimum[1]), int(supply[1]), int(throughput[1])
        if required <= 0:
            return False
        days = ceil(required / daily) if daily else None
        end = start + timedelta(days=days + review) if days and start else None
        cost = number(price)
        on_time = end is not None and (deadline is None or end <= deadline)
        valid = cost <= remaining and required <= available and on_time
        expected = {
            "name": name, **(components or {"estimated_cost_usd": cost}),
            "required_per_arm": required, "available_per_arm": available, "daily_per_arm": daily,
            "fits_inventory": required <= available and daily > 0, "start_date": start.isoformat() if start else None,
            "delivery_days": days, "review_days": review, "result_date": end.isoformat() if end else None,
            "approximate_mde_pp": round(280 / (2 * required)**0.5, 1),
            "fits_budget": cost <= remaining, "feasible": valid,
        }
        if deadline:
            expected.update(deadline=deadline.isoformat(), fits_deadline=on_time)
        if not any(matches_quote(slot, expected) for slot in slots):
            return False
        options.append(expected)
    best = max(options, key=lambda x: (x["feasible"], x.get("fits_deadline", True),
                                       x["fits_budget"], x["required_per_arm"]))
    return (matches_quote(test, best) and "selected_slot" in test
            and test["selected_slot"] == (best["name"] if best["feasible"] else None))


def switching_rule(request, rule):
    """The proposed action must improve the requested primary objective."""
    improvement = {
        "cost_per_outcome": "reduces cost per qualifying outcome",
        "max_confirmed_outcomes": "increases qualifying outcomes",
        "net_value": "increases net contribution",
    }[request["objective"]]
    event = request["success_event"].replace("_", " ")
    metric = request["secondary_metric"].replace("_", " ")
    limit = f"{request['secondary_operator']} {float(request['secondary_limit_pct']):g}%"
    expected = (f"Switch only if B {improvement} for {event} and {metric} stays {limit} "
                "after both arms settle. Keep A if inconclusive.")
    return " ".join(rule.split()) == expected


def proposed_tests(request, source, plan):
    proposals = [item for item in plan["comparisons_json"] if item["status"] == "proposed"]
    question = request["question"]
    remaining = number(plan["unallocated_budget_usd"])
    signed = {key: limit for key, limit in latest_limits(source["limits"]).items()
              if "after delivery" in limit["reason"].lower() and "per arm" in limit["reason"].lower()}
    explicit = None if signed else price_components(question)
    conditional = re.search(r"test for (ad_\d+) only if .*?settled count of zero", question)
    if conditional:
        zero = any(row["ad_id"] == conditional[1] and row["eligible"] and row["outcome"]
                   and row["outcome"]["count"] == 0 for row in source["deliveries"])
        if zero != bool(proposals):
            return False
    required = re.search(
        r"draft creative question|propose (?:a|an|one) |design (?:a|an) (?:test|comparison)|"
        r"give a (?:controlled )?follow-up|specify a follow-up|propose a next edit|"
        r"recommend a single opening edit|testable sentence", question, re.I
    )
    confounded = any(t.get("support") == "separate cohorts" for t in plan["comparisons_json"])
    if not proposals and (explicit is not None or signed or required or confounded):
        return False
    for test in proposals:
        if test["comparison_id"] is not None or len(set(test["arms"])) != 2:
            return False
        if not test["varied"] or not test["held_fixed"] or not test["decision_rule"].strip():
            return False
        base = next((row for row in source["deliveries"] if row["eligible"] and row["ad_id"] == test["base_ad"]
                     and row["scope_id"] == test["scope_id"]), None)
        if not base or (conditional and test["base_ad"] != conditional[1]):
            return False
        market = re.search(r"test slot in (.+?) using", question)
        if market and market[1] != base["region"]:
            return False
        if "audience-message" in question.lower():
            if "engineering" not in test["arms"][1].lower() or "copy" in test["held_fixed"]:
                return False
        if not re.search(r"\brandomize\b", test.get("assignment", ""), re.I):
            return False
        if "disjoint" not in test["assignment"] or "power" not in test["assignment"]:
            return False
        if not switching_rule(request, test["decision_rule"]):
            return False
        if not same_number(test.get("available_for_test_usd"), remaining):
            return False
        if signed:
            limit = signed.get((test["scope_id"], test["base_ad"]))
            if not limit or test.get("quote_id") != limit["limit_id"]:
                return False
            if not validate_schedule(test, request, limit["reason"], remaining):
                return False
        else:
            if {"quote_id", "slots", "selected_slot"}.intersection(test):
                return False
            expected = {**explicit, "fits_budget": explicit["estimated_cost_usd"] <= remaining} if explicit else {}
            if not matches_quote(test, expected):
                return False
        if signed or explicit:
            # The numbers and flags above were checked from source. Rendering
            # those fields again also catches changes to prose and citations.
            conclusion = trial_conclusion(test)
            source_id = test.get("quote_id", request["case_id"])
            if not plan["rationale"].endswith(conclusion):
                return False
            if not any(ref["source_id"] == source_id and ref["detail"] == conclusion
                       for ref in plan["evidence_refs_json"]):
                return False
    return True
