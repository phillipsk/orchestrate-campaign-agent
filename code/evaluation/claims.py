"""Check the agent's client-facing statements against independently verified facts.

The receipt and finding checks cover the agent's structured prose. Clause checks
are a backstop for extra assertions, not a general-purpose language verifier.
"""

import re
from collections import Counter

from .decision import metric_key, number
from .sources import grouped


def asserts(text, predicate):
    """Look for affirmative predicates, keeping negation local to each clause."""
    for clause in re.split(r"(?<=[.!?;])\s+|,\s+|\b(?:but|however|yet)\b", text, flags=re.I):
        for match in re.finditer(predicate, clause, re.I):
            if not re.search(r"\b(?:no|not|never|cannot|avoid|don't|doesn't|can't|without)\b",
                             clause[:match.start()], re.I):
                return True
    return False


def booking_terms(metric):
    """Recover the figures for this line from the metrics checked by check_allocation."""
    projection = metric.get("projection", {})
    count, primary, secondary = metric["outcomes"], metric["primary"], metric["secondary"]
    if projection:
        text = f"{projection['outcomes']} projected outcomes"
        if "net_value_usd" in projection:
            text += (f" at ${projection['unit_value_usd']:.2f} less ${projection['incentive_usd']:.2f} incentive each, "
                     f"net ${projection['net_value_usd']:.2f} after media")
    elif not count:
        text = "zero confirmed outcomes" if count == 0 else "outcomes " + primary["status"]
    elif primary["name"] == "net_value" and primary["value"] is not None:
        efficiency = number(primary["value"]) / number(metric["spend_usd"])
        text = f"${primary['value']:.2f} historical net, ${efficiency:.2f} per dollar"
    else:
        text = f"{count} outcomes at ${metric['spend_usd'] / count:.2f} each"
    rate = projection.get("market_rate", secondary["value"])
    if rate is not None:
        num = projection.get("numerator", secondary["numerator"])
        den = projection.get("denominator", secondary["denominator"])
        text += f", {secondary['name'].replace('_', ' ')} {num}/{den} or {rate:.2f}%"
        if rate == secondary["limit"] and secondary["meets_limit"]:
            text += " exactly at the inclusive limit"
    return text


def receipt_matches(source, plan):
    """Require one matching instruction per funded line and one for any idle dollars."""
    rationale = plan["rationale"]
    markets = {(r["scope_id"], r["ad_id"]): r["region"] or r["country"] for r in source["deliveries"]}
    metrics = {metric_key(m): m for m in plan["decision_metrics_json"]}
    expected, choices = [], []
    for item in plan["allocations_json"]:
        key = metric_key(item)
        if key not in markets or key not in metrics:
            return False
        expected.append((number(item["allocation_usd"]), key[1], markets[key], booking_terms(metrics[key])))
        projection = metrics[key].get("projection", {})
        if "option" in projection:
            choices.append(projection)
    pattern = r"\bBook \$(\d+(?:\.\d+)?) for (\w+) in (.+?) \(([^()]*)\)\."
    actual = [(number(price), ad, market, detail) for price, ad, market, detail in re.findall(pattern, rationale)]
    if Counter(actual) != Counter(expected):
        return False
    remaining = number(plan["unallocated_budget_usd"])
    withheld = [number(v) for v in re.findall(r"\$(\d+(?:\.\d+)?) unallocated\b", rationale)]
    if withheld != ([remaining] if remaining else []):
        return False
    if ("Hold the rollout." in rationale) != (not expected and remaining > 0):
        return False
    if ("The rollout budget is already assigned." in rationale) != (not expected and not remaining):
        return False

    # Recognize only the booked option. Removing it leaves conflicting
    # instructions visible, even if a valid receipt is also present.
    rest = re.sub(pattern, "", rationale)
    if choices:
        orders = sum(c["outcomes"] for c in choices)
        selection = f"Choose the {choices[0]['option']} for {orders} projected fulfilled orders"
        if len(choices) != len(expected) or any(c["option"] != choices[0]["option"] for c in choices):
            return False
        if selection not in rest:
            return False
        rest = rest.replace(selection, "", 1)
    elif len(expected) == 1 and any(
            m.get("projection", {}).get("price_usd") == expected[0][0] for m in metrics.values()):
        rest = rest.replace("Book one complete reservation at its signed price.", "", 1)
    for test in plan["comparisons_json"]:
        if test.get("selected_slot"):
            rest = rest.replace(f"Choose {test['selected_slot']}.", "", 1)
    # Future conditional actions do not authorize additional spending today.
    for sentence in re.split(r"(?<=[.?!;])\s+", rest):
        if re.search(r"\b(?:if|once|when|unless)\b", sentence, re.I):
            continue
        if re.match(r"(?:please |we (?:should |recommend ))?"
                    r"(?:book|spend|fund|choose|allocate|buy|launch|promote|roll out)\b", sentence, re.I):
            return False
    return True


def changed_dimensions(records, deliveries):
    """Rebuild the set of material differences from the served payload and handoff."""
    labels = {"ad_copy": "copy", "cta": "CTA", "media_path": "creative asset", "region": "market",
              "country": "country", "language": "audience language", "platform": "platform",
              "channel": "placement", "audience": "audience", "age_band": "age band",
              "device": "device", "os": "OS"}
    rows = [deliveries[r["delivery_id"]] for r in records]
    changed = {label for key, label in labels.items() if len({d[key] for d in rows}) > 1}
    windows = {(min(x["segment_start_ms"] for x in d["segments"]),
                max(x["segment_end_ms"] for x in d["segments"])) for d in rows if d["segments"]}
    if len(windows) > 1:
        changed.add("served playback window")
    # A single replacement file can contain more than one intervention.
    design = " ".join(r["changed_element"] for r in records).lower()
    both = re.search(r"changed in both ([^.]+?) and ([^.]+)\.", design)
    if both and "creative asset" in changed:
        changed.remove("creative asset")
        changed.update(both.groups())
    if re.search(r"\b(?:changed|different)\b[^.]*\bdestination\b|\bdestination changed\b", design):
        changed.add("edition and destination")
    return changed


def support_level(records, deliveries, results, changes):
    """Recover the comparison unit before reading the claim."""
    arms = grouped(records, "arm_id")
    for assignments in arms.values():
        keys = {(deliveries[r["delivery_id"]]["scope_id"], deliveries[r["delivery_id"]]["ad_id"])
                for r in assignments}
        if len(keys) > 1:
            return "separate cohorts"
        if len(assignments) > 1 and not all(
            re.search(r"disjoint|deduplicat|mutually exclusive|assigned treatment has multiple deliveries",
                      r["assignment_method"] + " " + r["held_fixed"], re.I) for r in assignments
        ):
            return "separate cohorts"
    if any(a["primary"]["value"] is None or a["secondary"]["meets_limit"] is None for a in results):
        return "incomplete"
    return "single change" if len(changes) == 1 else "whole ad"


def attribution_matches(source, plan):
    records = grouped(source["comparisons"], "comparison_id")
    deliveries = {d["delivery_id"]: d for d in source["deliveries"]}
    assigned_ids = {r["delivery_id"] for r in source["comparisons"]}
    excluded = {(d["ad_id"], key) for key, d in deliveries.items()
                if key in assigned_ids and not d["eligible"]}
    reported_exclusions = set(re.findall(
        r"For (\w+), (\w+) falls outside the eligible rollout scope\.", plan["rationale"]))
    if reported_exclusions != excluded:
        return False
    funded = {metric_key(x) for x in plan["allocations_json"]}
    for test in plan["comparisons_json"]:
        if test["status"] != "analyzed":
            continue
        key = test["comparison_id"]
        assigned = records[key]
        changes = changed_dimensions(assigned, deliveries)
        reported = {label.split(" (")[0] for label in test["varied"]}
        if "caption language" in reported:
            reported.remove("caption language")
            reported.add("copy")
        # An asset attribute may also be described by its head noun.
        for name in changes - reported:
            noun = name.split()[-1]
            if noun in reported:
                reported.remove(noun)
                reported.add(name)
        if changes != reported or changes.intersection(test["held_fixed"]):
            return False
        level = support_level(assigned, deliveries, test["arm_results"], changes)
        if not assigned or test.get("support") != level:
            return False
        if level == "separate cohorts" and not any(r.get("strata") for r in test["arm_results"]):
            return False
        if level == "whole ad":
            if len(test["varied"]) < 2 or "individual effects remain unknown" not in test["finding"]:
                return False
            if any(v.startswith("caption language") for v in test["varied"]) and "CTA" in changes:
                if "Translation alone cannot be credited for that difference." not in test["finding"]:
                    return False
        randomized = all(re.search(r"\brandom(?:ized|ization)?\b", r["assignment_method"], re.I)
                         and not re.search(r"\b(?:not|never|non)[ -]random", r["assignment_method"], re.I)
                         for r in assigned)
        if level != "single change" or not randomized:
            if asserts(test["finding"] + " " + plan["rationale"],
                       r"\b(?:caused?|credited?|credit|isolates?|doubled?|drove|attributable|proved?|had no effect|"
                       r"accounts? for|explains?|came from|was responsible for|is responsible for|resulted from)\b"):
                return False
        # The comparison citation contains the observed results only. Reconcile
        # the separately appended rollout statement with the placements actually bought.
        cited = [ref["detail"] for ref in plan["evidence_refs_json"] if ref["source_id"] == key]
        if len(cited) != 1 or not test["finding"].startswith(cited[0]):
            return False
        rollout = test["finding"][len(cited[0]):].strip()
        rows = [deliveries[r["delivery_id"]] for r in assigned]
        booked = {d["ad_id"] for d in rows if (d["scope_id"], d["ad_id"]) in funded}
        if booked:
            match = re.fullmatch(r"The current rollout uses (\w+(?:, \w+)*)\.", rollout)
            if not match or set(match[1].split(", ")) != booked:
                return False
        elif rollout != "Neither tested variant receives rollout funding here.":
            return False
    return True


def peer_use_matches(request, source, evidence, plan):
    """A matched engagement rate can be descriptive. No peer establishes a client target."""
    peers = evidence.get("peer_deliveries", [])
    if not peers:
        return True
    ids = set(re.findall(r"\bdelivery_\d+\b", request["question"]))
    peer = next((d for d in peers if d["delivery_id"] in ids), peers[0])
    cited = [ref for ref in plan["evidence_refs_json"] if ref["source_id"] == peer["delivery_id"]
             and peer["delivery_id"] in ref["detail"] and ref["detail"] in plan["rationale"]]
    if len(cited) != 1:
        return False
    signal = next((r for r in reversed(peer["funnel"])
                   if r["event"] in {"outbound_click", "engagement_interaction"}), None)
    scope = ("region", "country", "audience", "channel", "platform", "language", "age_band", "device", "os")
    comparable = False
    if signal and signal["count"] is not None and peer["impressions"]:
        label = signal["measurement_definition"]
        for row in source["deliveries"]:
            if not row["eligible"] or not row["impressions"] or any(row[k] != peer[k] for k in scope):
                continue
            client = next((r for r in reversed(row["outcome_reports"])
                           if r["stage"] == "funnel" and r["event"] == signal["event"]), None)
            if (client and client["count"] is not None and label and client["measurement_definition"] == label
                    and not re.search(r"\b(?:partial|incomplete)\b", label, re.I)):
                comparable = True
                if "benchmark_use" in cited[0]:
                    observed = f"{client['count']}/{row['impressions']} ({100 * client['count'] / row['impressions']:.2f}%)"
                    if observed not in cited[0]["detail"]:
                        return False
                break
    # Older archived runs expressed the role only in the citation text.
    role = "descriptive" if "descriptive" in cited[0]["detail"].lower() else "idea"
    if role != ("descriptive" if comparable else "idea") or cited[0].get("benchmark_use", role) != role:
        return False
    return not asserts(plan["rationale"], r"\b(?:target|benchmark|KPI|goal)\b")


def check_claims(request, source, evidence, plan):
    return {
        "rationale_allocations": receipt_matches(source, plan),
        "comparison_attribution": attribution_matches(source, plan),
        "peer_benchmark_use": peer_use_matches(request, source, evidence, plan),
    }
