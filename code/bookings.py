"""Allocate divisible spend or enumerate mutually exclusive contracts."""

import re
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN
from itertools import combinations

from metrics import money


@dataclass
class Placement:
    rows: list
    metric: dict
    limit: dict | None
    exclusion: str = ""
    amount: Decimal = Decimal(0)

    @property
    def ad(self):
        return self.rows[0]["ad_id"]

    @property
    def scope(self):
        return self.rows[0]["scope_id"]

    @property
    def market(self):
        return self.rows[0]["region"] or self.rows[0]["country"]

    @property
    def efficiency(self):
        primary = self.metric["primary"]
        yield_value = primary["value"] if primary["name"] == "net_value" else self.metric["outcomes"]
        return money(yield_value) / money(self.metric["spend_usd"])

    def room(self, budget, scope_used):
        caps = [budget]
        scope_cap = self.rows[0]["scope_cap"]
        if scope_cap is not None:
            caps.append(money(scope_cap) - scope_used)
        if self.limit:
            if self.limit["max_spend_usd"] is not None:
                caps.append(money(self.limit["max_spend_usd"]))
            if self.limit["remaining_capacity"] is not None and self.metric["outcomes"]:
                capacity = self.limit["remaining_capacity"]
                caps.append(money(self.metric["spend_usd"]) * capacity / self.metric["outcomes"])
        return max(Decimal(0), min(caps)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)


def disqualification(item, evidence):
    rules = evidence["requirements"]
    metric = item.metric
    if not evidence["brief"]:
        return "missing campaign brief"
    if not item.rows[0]["eligible"]:
        return "outside the approved audience or market"
    for row in item.rows:
        clearance = evidence.get("creative_eligibility", {}).get(row["delivery_id"])
        if clearance and not clearance["allowed"]:
            return clearance["reason"]
    if metric["outcomes"] is None:
        return "qualifying outcome " + metric["primary"]["status"]
    if metric["outcomes"] < rules["minimum_outcomes"]:
        return f"{metric['outcomes']} confirmed, below the minimum of {rules['minimum_outcomes']}"
    if metric["primary"]["value"] is None or not metric["spend_usd"]:
        return "no usable economic measure"
    if metric["primary"]["name"] == "net_value" and metric["primary"]["value"] <= 0:
        return f"nonpositive net contribution of ${metric['primary']['value']:.2f}"
    # A signed fixed menu is approved on the projected rollout. Historical
    # rates remain visible, but do not impose a second per-placement limit.
    if rules.get("fixed_options"):
        return ""
    secondary = metric["secondary"]
    if secondary["meets_limit"] is None:
        return secondary["name"].replace("_", " ") + " " + secondary["status"]
    if not secondary["meets_limit"]:
        rate = secondary.get("upper_bound", secondary["value"])
        return f"{rate:.2f}% fails the {secondary['operator']} {secondary['limit']:g}% requirement"
    if not metric.get("routing_audit_passes", True):
        return "zero live-mode misroutes could not be verified"
    return ""


def allocate(placements, request, rules):
    """Record bookings on the placements and return the account-level decision."""
    budget = money(request["budget_usd"])
    feasible = [item for item in placements if not item.exclusion]
    if rules.get("unresolved"):
        return f"Request clarification before booking because the {rules['unresolved']}."
    if rules.get("fixed_options"):
        return allocate_fixed_options(feasible, request, rules)
    if ("full-budget alternatives" in request["question"].lower()
            or "no partial blocks" in request["question"].lower()
            or any("projection" in item.metric for item in placements)):
        available = []
        for item in feasible:
            projection = item.metric.get("projection")
            if projection and 0 < money(projection["price_usd"]) <= item.room(budget, 0):
                available.append(item)
        if available:
            chosen = max(available, key=lambda item: item.metric["primary"]["value"])
            chosen.amount = money(chosen.metric["projection"]["price_usd"])
            return "Book one complete reservation at its signed price. Projections round down to whole outcomes."
        return "No complete reservation clears the spending, profitability and eligibility conditions."

    # With constant returns per dollar, fill the most efficient eligible line first.
    # Carry the same booking order into the allocations and rationale.
    feasible.sort(key=lambda item: (-item.efficiency, item.scope, item.ad))
    placements[:] = feasible + [item for item in placements if item.exclusion]
    by_scope = defaultdict(Decimal)
    remaining = budget
    shared = money(rules["shared_cap_usd"]) if rules["shared_cap_usd"] is not None else None
    for item in feasible:
        amount = item.room(remaining, by_scope[item.scope])
        if shared is not None and item.ad in rules["shared_ads"]:
            amount = min(amount, shared)
            shared -= amount
        item.amount = amount
        by_scope[item.scope] += amount
        remaining -= amount
    if shared is not None:
        return f"The latest signed cap across {' and '.join(rules['shared_ads'])} is ${rules['shared_cap_usd']:g}."
    return ""


def fixed_options(question):
    """Read standalone and bundled booking lines with their own projected review cohorts."""
    standalone = re.findall(
        r"spend \$(\d+) on (ad_\d+) in ([\w -]+?) for (\d+) qualifying orders from "
        r"(\d+) installs with (\d+) expected uninstall", question, re.I,
    )
    options = []
    for price, ad, market, count, installs, events in standalone:
        options.append({(market, ad): (int(price), int(count), int(events), int(installs))})
    bundle = re.search(r"bundle:\s*spend (.+?)\. The bundle projects (.+?)\.", question, re.I)
    if bundle:
        lines = re.findall(r"\$(\d+) on ([\w -]+?) (ad_\d+) for (\d+)", bundle[1])
        cohorts = re.findall(r"(\d+)(?: uninstalls?)? from (\d+) ([\w -]+?) installs", bundle[2])
        audits = {market: (int(events), int(total)) for events, total, market in cohorts}
        if lines and all(market in audits for _, market, _, _ in lines):
            options.append({
                (market, ad): (int(price), int(count), *audits[market])
                for price, market, ad, count in lines
            })
    return options


def allocate_fixed_options(placements, request, rules):
    options = fixed_options(request["question"])
    eligible = {(item.market, item.ad): item for item in placements}
    budget = money(request["budget_usd"])
    market_cap = rules["market_limit_pct"]
    candidates, rejected = [], []
    for size in range(1, len(options) + 1):
        for subset in combinations(options, size):
            lines = {key: values for option in subset for key, values in option.items()}
            if len(lines) != sum(map(len, subset)) or not lines.keys() <= eligible.keys():
                continue
            used = defaultdict(int)
            violations = []
            for key, (price, _, events, installs) in lines.items():
                item = eligible[key]
                if item.room(budget, used[item.scope]) < price:
                    break
                if not 0 <= events <= installs or not installs:
                    break
                if market_cap is not None and events * 100 > installs * money(market_cap):
                    violations.append(f"{item.market} at {events}/{installs} ({100 * events / installs:.2f}%)")
                used[item.scope] += price
            else:
                cost, orders, events, installs = map(sum, zip(*lines.values()))
                if cost <= budget and events * 100 <= money(request["secondary_limit_pct"]) * installs:
                    name = "bundle" if any(len(option) > 1 for option in subset) else "standalone bookings"
                    if violations:
                        rejected.append((orders, name, " and ".join(violations)))
                    else:
                        candidates.append((orders, events, installs, name, lines))
    if not candidates:
        return "No complete set of authorized bookings clears all projected limits."
    orders, total_events, total_installs, name, lines = max(candidates, key=lambda option: option[0])
    rate = 100 * total_events / total_installs
    for key, (price, count, events, installs) in lines.items():
        item = eligible[key]
        item.amount = money(price)
        item.metric["projection"] = {
            "status": "projected", "option": name, "price_usd": price, "outcomes": count,
            "numerator": events, "denominator": installs, "market_rate": 100 * events / installs,
            "portfolio_rate": rate,
        }
    rationale = (
        f"Choose the {name} for {orders} projected fulfilled orders, with {total_events} uninstalls "
        f"from {total_installs} installs ({rate:.2f}% combined)."
    )
    if market_cap is not None:
        rationale += f" Each market must also stay at or below {market_cap:g}%."
        if rejected:
            volume, alternative, breach = max(rejected)
            if volume > orders:
                rationale += (
                    f" The {alternative} would yield {volume} projected orders but exceed "
                    f"the market limit in {breach}."
                )
    return rationale
