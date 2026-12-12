"""Reconcile the cited metrics and check whether the proposed spend is justified."""

import operator
import re
from collections import defaultdict
from decimal import Decimal
from itertools import combinations

from .sources import latest_limits


OPERATORS = {"<=": operator.le, ">=": operator.ge, ">": operator.gt, "<": operator.lt}


def number(value):
    return Decimal(str(value))


def same_number(value, expected):
    if expected is None or value is None:
        return value is expected
    return abs(number(value) - number(expected)) <= Decimal("0.000001")


def metric_key(metric):
    return metric["scope"]["scope_id"], metric["ad_variant_id"]


def secondary_result(request, rows):
    reports = [row["secondary"] for row in rows]
    threshold = number(request["secondary_limit_pct"])
    if any(row is None or (row["numerator"] is None and not row["settles_on"]) for row in reports):
        return "unavailable", None, None, {}
    if any(row["numerator"] is None for row in reports):
        text = request["question"].lower()
        # Verify the signed counts against both the adjudicated roster and
        # the report denominator. Do not infer a ceiling from a pending count.
        size = reports[0]["denominator"]
        cohort = re.search(r"fixed (\d+)[ -](\w+) cohort\D+(\d+) [^.,]+?adjudicated", text)
        checked = re.search(r"(\d+) misroutes? among (?:the )?(\d+) adjudicated", text)
        certified = cohort and any(
            re.search(r"\b(?:verified|guaranteed|confirmed|certified) (?:that )?(?:every|each) "
                      rf"unresolved {cohort[2]} can add (?:no more than|at most) (?:1|one) misroute\b", clause)
            and not re.search(r"\b(?:never|not|cannot|withdrawn|uncertain|unconfirmed|may|might|could|possibly)"
                              r"\b|n['’]t\b", clause)
            and re.search(rf"\bdenominator (?:remains|stays|is fixed at) {size}\b", clause)
            for clause in text.split("."))
        if (len(rows) == 1 and size and request["secondary_operator"] == "<=" and cohort and checked
                and re.search(r"worst\Wcase|maximum|highest possible|least favorable|upper bound", text)
                and certified
                and size == int(cohort[1]) and int(cohort[3]) == int(checked[2])
                and 0 <= int(checked[1]) <= int(checked[2]) <= size):
            count, resolved = map(int, checked.groups())
            upper = Decimal((count + size - resolved) * 100) / size
            return "partial_window", None, upper <= threshold, {
                "lower_bound": Decimal(count * 100) / size, "upper_bound": upper,
                "tolerated_additional": max(0, int(threshold * size / 100) - count),
            }
        return "pending", None, None, {}
    denominator = sum(row["denominator"] or 0 for row in reports)
    if denominator == 0:
        return "unavailable", None, None, {}
    numerator = sum(row["numerator"] for row in reports)
    rate = Decimal(100 * numerator) / denominator
    return "confirmed", rate, OPERATORS[request["secondary_operator"]](rate, threshold), {}


def net_unit(request, ad):
    if request["outcome_value_usd"]:
        return number(request["outcome_value_usd"])
    # Select the most recent applicable price for *this ad*. A future
    # revision or an unrelated earlier publication does not price this unit.
    revisions = {}
    for sentence in re.split(r"(?<=[.!?;])\s+", request["question"]):
        if "contribution terms" not in sentence.lower():
            continue
        day = re.search(r"published and effective on (\d{4}-\d{2}-\d{2})", sentence, re.I)
        if day and day[1] <= request["as_of"]:
            quote = re.search(r"\$(\d+(?:\.\d+)?) (?:per qualifying unit )?for " + re.escape(ad) + r"\b",
                              sentence, re.I)
            if quote:
                revisions[day[1]] = number(quote[1])
    return revisions[max(revisions)] if revisions else None


def facts(request, rows, limit=None):
    spend = sum(number(row["spend_usd"]) for row in rows)
    outcomes = [row["outcome"] for row in rows]
    count = None
    if all(row and row["count"] is not None for row in outcomes):
        count = sum(row["count"] for row in outcomes)
    pending = (count is None and all(row and (row["count"] is not None or row["settles_on"]) for row in outcomes))
    value = None
    projection = {}
    incentive = number(request["incentive_cost_usd"] or 0)
    if limit and count is not None and spend and re.search(
        r"signed (indivisible booking|account finance terms)", limit["reason"], re.I
    ):
        price = number(limit["max_spend_usd"])
        projected = price * count // spend
        projection = {"price_usd": price, "outcomes": projected}
        unit = re.search(r"Contribution is \$([\d.]+) per", limit["reason"])
        value = projected
        if unit:
            value = projected * (number(unit[1]) - incentive) - price
            projection.update(unit_value_usd=number(unit[1]), incentive_usd=incentive, net_value_usd=value)
    elif count is not None:
        if request["objective"] == "max_confirmed_outcomes":
            value = count
        elif request["objective"] == "net_value":
            unit = net_unit(request, rows[0]["ad_id"])
            if unit is not None:
                value = count * (unit - incentive) - spend
        elif count:
            value = spend / count
    status = "projected" if projection else "confirmed"
    if value is None:
        status = "pending" if pending else "unavailable"
    audits = [row["secondary"] for row in rows]
    numerator = sum(x["numerator"] for x in audits) if all(x and x["numerator"] is not None for x in audits) else None
    return {
        "count": count, "spend": spend, "primary": value, "status": status,
        "secondary": secondary_result(request, rows), "projection": projection,
        "numerator": numerator, "denominator": sum(x["denominator"] or 0 for x in audits if x) or None,
        "deliveries": {row["delivery_id"] for row in rows},
    }


def metrics_match(request, metric, truth):
    primary, secondary = metric["primary"], metric["secondary"]
    status, value, passed, bounds = truth["secondary"]
    units = {"outcomes", "count"} if request["objective"] == "max_confirmed_outcomes" else {"USD"}
    return (
        primary["name"] == request["objective"]
        and primary["unit"] in units
        and primary["status"] == truth["status"]
        and same_number(primary["value"], truth["primary"])
        and metric["outcomes"] == truth["count"]
        and metric.get("qualifying_outcomes", truth["count"]) == truth["count"]
        and set(metric["delivery_ids"]) == truth["deliveries"]
        and same_number(metric["spend_usd"], truth["spend"])
        and ("projection" not in metric or metric["projection"].get("status") == "projected")
        and all(same_number(metric.get("projection", {}).get(k), v) for k, v in truth["projection"].items())
        and secondary["name"] == request["secondary_metric"]
        and secondary["unit"] == "percent" and secondary["status"] == status
        and secondary["operator"] == request["secondary_operator"]
        and same_number(secondary["limit"], request["secondary_limit_pct"])
        and same_number(secondary["value"], value)
        and secondary["meets_limit"] is passed
        and secondary["numerator"] == truth["numerator"] and secondary["denominator"] == truth["denominator"]
        and all(same_number(secondary.get(k), v) for k, v in bounds.items())
    )


def fixed_options(request, groups, metrics, amounts, caps):
    """Enumerate the signed standalone options and the mutually exclusive bundle."""
    text = request["question"]
    standalone = re.findall(
        r"spend \$(\d+) on (ad_\d+) in (.+?) for (\d+) qualifying orders from (\d+) installs with (\d+)", text
    )
    bundle = re.findall(r"\$(\d+) on (\w+) (ad_\d+) for (\d+)", text)
    counts = {city: (int(events), int(total)) for events, total, city in
              re.findall(r"(\d+) (?:uninstall )?from (\d+) (\w+) installs", text)}
    if not standalone or not bundle:
        return False
    pairs = {(rows[0]["region"], key[1]): key for key, rows in groups.items() if rows[0]["eligible"]}
    singles = [(pairs[city, ad], int(cost), int(count), int(events), int(total))
               for cost, ad, city, count, total, events in standalone]
    options = [combo for size in range(1, len(singles) + 1) for combo in combinations(singles, size)]
    options.append([(pairs[city, ad], int(cost), int(count), *counts[city]) for cost, city, ad, count in bundle])
    qualifier = r"\b(?:per|each|every|any|no)\W+(?:\w+\s+)?market\b"
    local = [sentence for sentence in re.split(r"(?<=[.!?])\s+", text.lower())
             if re.search(qualifier, sentence) or ("%" in sentence and re.search(r"\bmarkets?\b", sentence))]
    rates = re.findall(r"(\d+(?:\.\d+)?)\s*%", " ".join(local))
    if local and (len(local) != 1 or len(rates) != 1 or not re.search(qualifier, local[0])):
        return False
    ceiling = number(rates[0]) if rates else None
    valid = []
    for index, option in enumerate(options):
        if sum(x[1] for x in option) > number(request["budget_usd"]):
            continue
        if any(not total or not 0 <= events <= total for _, _, _, events, total in option):
            continue
        rate = Decimal(sum(x[3] for x in option) * 100) / sum(x[4] for x in option)
        if rate > number(request["secondary_limit_pct"]):
            continue
        if any(price > caps.get(key, 0) or (ceiling is not None and events * 100 > ceiling * total)
               for key, price, _, events, total in option):
            continue
        expected = {
            key: {"price_usd": price, "outcomes": count, "numerator": events, "denominator": total,
                  "portfolio_rate": rate, "market_rate": Decimal(100 * events) / total}
            for key, price, count, events, total in option
        }
        label = "bundle" if index == len(options) - 1 else "standalone bookings"
        valid.append((sum(x[2] for x in option), expected, label))
    if not valid:
        return not amounts
    # Ties leave the client more than one optimal booking. Keep all of them.
    best = max(score for score, _, _ in valid)
    projected = {key: m["projection"] for key, m in metrics.items() if "projection" in m}
    return any(
        score == best and amounts == {key: x["price_usd"] for key, x in expected.items()}
        and projected.keys() == expected.keys() and all(p.get("option") == label for p in projected.values())
        and all(same_number(projected[key].get(field), value)
                for key, projection in expected.items() for field, value in projection.items())
        for score, expected, label in valid
    )


def shared_limit(request):
    """Audit price/date adjacency in shared allowance clauses, independent of the plan's extracted terms."""
    date = r"\b(\d{4}-\d{2}-\d{2})\b"
    price = r"\$(\d+(?:\.\d+)?)"
    pattern = re.compile(date + r"[^\d$]*" + price + "|" + price + r"[^\d$]*" + date)
    ads, caps = set(), []
    active = False
    for sentence in re.split(r"(?<=[.!?])\s+", request["question"].lower()):
        if (("$" in sentence or "ad_" in sentence)
                and re.search(r"\b(?:shared?|combined|joint|pooled|aggregate)\b", sentence)
                and re.search(r"\b(?:cap|limit|ceiling)\b", sentence)):
            active = True
            ads.update(re.findall(r"\bad_\d+\b", sentence))
        else:
            if not active or not re.match(
                    r"(?:(?:it |(?:the|this) \w+ )?(?:updated|effective|revised)\b"
                    r"|as of \d{4}-\d{2}-\d{2},? (?:it|(?:the|this) (?:ceiling|cap|limit))\b)", sentence):
                continue
            if not pattern.search(sentence):
                raise ValueError("Missing dated revision of shared cap")
        pairs = pattern.findall(sentence)
        if len(pairs) != sentence.count("$") or len(pairs) != len(re.findall(date, sentence)):
            raise ValueError("Inconsistent shared price and date pairs")
        for before, amount, value, after in pairs:
            if (before or after) <= request["as_of"]:
                caps.append((before or after, number(amount or value)))
    if not active:
        return set(), number(request["budget_usd"])
    current = max((day for day, _ in caps), default=None)
    limits = {amount for day, amount in caps if day == current}
    if len(ads) < 2 or len(limits) != 1:
        raise ValueError("Missing or conflicting shared cap")
    return ads, limits.pop()


def check_allocation(request, source, eligibility, plan):
    groups = defaultdict(list)
    for row in source["deliveries"]:
        groups[row["scope_id"], row["ad_id"]].append(row)
    limits = latest_limits(source["limits"])
    metrics = {metric_key(item): item for item in plan["decision_metrics_json"]}
    allocations = plan["allocations_json"]
    amounts = {metric_key(item): number(item["allocation_usd"]) for item in allocations}
    budget, remaining = number(request["budget_usd"]), number(plan["unallocated_budget_usd"])
    checks = {
        "budget_reconciles": (
            remaining >= 0 and sum(amounts.values()) + remaining == budget
            and len(amounts) == len(allocations)
            and all(amount > 0 and amount * 100 == int(amount * 100) for amount in amounts.values())
        ),
        "eligible_placements": amounts.keys() <= groups.keys(),
        "decision_metrics": bool(groups) and set(metrics) == set(groups)
        and len(metrics) == len(plan["decision_metrics_json"]),
        "confirmed_outcomes": True, "secondary_limit": True, "scope_and_ad_caps": True,
    }
    text = request["question"]
    minimum = re.search(r"(?:no fewer than|at least|minimum of) (\d+) confirmed outcomes", text, re.I)
    fixed = bool(re.search(r"fixed booking options|bundle projects|booking options .*cannot be prorated", text, re.I))
    shared_ads, shared_cap = shared_limit(request)
    shared_spend = sum(amount for (_, ad), amount in amounts.items() if ad in shared_ads)
    checks["scope_and_ad_caps"] &= shared_spend <= shared_cap
    scope_spend = defaultdict(Decimal)
    for (scope, _), amount in amounts.items():
        scope_spend[scope] += amount

    caps, ranking, bookings = {}, {}, {}
    for key, rows in groups.items():
        scope, ad = key
        limit = limits.get(key)
        truth = facts(request, rows, limit)
        checks["decision_metrics"] &= key in metrics and metrics_match(request, metrics[key], truth)
        count, spend, value = truth["count"], truth["spend"], truth["primary"]
        eligible = all(
            row["eligible"] and eligibility.get(row["delivery_id"], {}).get("allowed", True) for row in rows
        )
        secondary_ok = fixed or truth["secondary"][2] is True
        if re.search(r"\b(?:0|no|zero) live[ -]mode misroutes?", text, re.I):
            for row in rows:
                audit = [item for item in row["secondary_reports"] if item["metric"] == "live_mode_misrouting_rate"]
                secondary_ok &= bool(audit and audit[-1]["numerator"] == 0 and audit[-1]["denominator"])
        confirmed = count is not None and count >= (int(minimum[1]) if minimum else 1)
        scope_cap = budget if rows[0]["scope_cap"] is None else number(rows[0]["scope_cap"])
        cap = min(scope_cap, budget)
        if limit and limit["max_spend_usd"] is not None:
            cap = min(cap, number(limit["max_spend_usd"]))
        if limit and limit["remaining_capacity"] is not None and count:
            cap = min(cap, (spend * limit["remaining_capacity"] * 100 // count) / 100)
        if key in amounts:
            checks["eligible_placements"] &= eligible
            checks["confirmed_outcomes"] &= confirmed
            checks["secondary_limit"] &= secondary_ok
            checks["scope_and_ad_caps"] &= amounts[key] <= cap and scope_spend[scope] <= scope_cap
        if not (eligible and confirmed and secondary_ok and value is not None and value > 0 and spend > 0):
            continue
        caps[key] = cap
        if truth["projection"]:
            if truth["projection"]["price_usd"] <= cap:
                bookings[key] = (value, truth["projection"]["price_usd"])
        else:
            ranking[key] = number(value if request["objective"] == "net_value" else count) / spend

    if fixed:
        checks["objective"] = fixed_options(request, groups, metrics, amounts, caps)
    elif bookings or "complete block at its signed amount" in text or "full-budget alternatives" in text:
        best = max((value for value, _ in bookings.values()), default=None)
        checks["objective"] = any(
            value == best and amounts == {key: price} for key, (value, price) in bookings.items()
        ) if bookings else not amounts
    else:
        # A feasible shift from a weaker funded candidate or an idle dollar is evidence of a missed opportunity.
        checks["objective"] = amounts.keys() <= ranking.keys()
        for key, score in ranking.items():
            scope, ad = key
            if caps[key] <= amounts.get(key, 0):
                continue
            limit = groups[key][0]["scope_cap"]
            scope_full = limit is not None and scope_spend[scope] >= number(limit)
            shared_full = ad in shared_ads and shared_spend >= shared_cap
            if remaining > 0 and not scope_full and not shared_full:
                checks["objective"] = False
            for funded in amounts:
                if (scope_full and funded[0] != scope) or (shared_full and funded[1] not in shared_ads):
                    continue
                if ranking.get(funded, 0) < score:
                    checks["objective"] = False
    return checks
