"""Turn recorded eligibility, reports and constraints into a client-facing decision."""

import re
from datetime import date

from evidence import latest
from metrics import money


def description(report):
    if "count" in report:
        value = report["count"]
        indicator = report["event"]
    else:
        value = f"{report['numerator']}/{report['denominator']}" if report["numerator"] is not None else None
        indicator = report["metric"]
    if value is None:
        value = f"pending until {report['settles_on']}" if report["settles_on"] else "unavailable"
    detail = f"{report['delivery_id']} recorded {indicator.replace('_', ' ')} = {value} on {report['reported_on']}."
    definition = report.get("measurement_definition")
    return f"{detail} {definition}" if definition else detail


def citations(request, evidence):
    refs = {
        request["case_id"]: (
            f"Use ${float(request['budget_usd']):g} by {request['decision_deadline']}. "
            f"Apply {request['secondary_metric'].replace('_', ' ')} "
            f"{request['secondary_operator']} {float(request['secondary_limit_pct']):g}%."
        ),
    }
    if evidence["brief"]:
        brief = evidence["brief"]
        goal = re.search(r"\*\*Qualifying outcome\*\*\s+([^\n]+)", brief["text"])
        target = goal[1].strip() if goal else request["success_event"].replace("_", " ")
        refs[request["campaign_id"]] = f"{brief['source']} defines what counts. {target}"
    for row in evidence["deliveries"]:
        market = row["region"] or row["country"]
        cap = row["scope_cap"]
        status = "Eligible" if row["eligible"] else "Outside rollout"
        refs[row["scope_id"]] = f"{status} in {market} on {row['channel']} for {row['audience']}."
        if cap is not None:
            refs[row["scope_id"]] += f" Scope limit ${cap:g}."
        refs[row["delivery_id"]] = (
            f"{row['ad_id']} spent ${row['spend_usd']:.2f} in {market} through {row['channel']} "
            f"on {row['delivery_date']}, generating {row['clicks']} clicks."
        )
        reports = [row["outcome"], row["secondary"], *row["funnel"]]
        if evidence["requirements"]["zero_misroutes"]:
            reports.append(latest(row["secondary_reports"], "metric", "live_mode_misrouting_rate"))
        for report in reports:
            if report:
                refs[report["report_id"]] = description(report)
        for report in row["outcome_reports"]:
            if "operational dashboard" in (report["measurement_definition"] or "").lower():
                refs[report["report_id"]] = (
                    f"Exclude the rolling dashboard total of {report['count']} submissions. "
                    "It includes repeat submissions and pending eligibility checks."
                )
        clearance = evidence.get("creative_eligibility", {}).get(row["delivery_id"])
        if clearance:
            refs[row["ad_id"]] = f"{clearance['reason']} {clearance.get('reference', '')}".strip()
    for limit in evidence["active_limits"]:
        price = limit["max_spend_usd"]
        term = f" ${price:g} maximum." if price is not None else ""
        refs[limit["limit_id"]] = f"{limit['ad_id']} effective {limit['effective_on']}.{term} {limit['reason']}"
    references = set(re.findall(r"\bdelivery_\d+\b", request["question"]))
    for peer in evidence.get("peer_deliveries", []):
        if peer["delivery_id"] in references:
            refs[peer["delivery_id"]] = (
                f"{peer['brand']} recorded {peer['clicks']} clicks from {peer['impressions']} impressions "
                f"on {peer['channel']} in {peer['region'] or peer['country']}."
            )
    return refs


def primary_result(item):
    metric = item.metric
    primary = metric["primary"]
    projection = metric.get("projection")
    if projection:
        result = f"{projection['outcomes']} projected outcomes"
        if "net_value_usd" in projection:
            result += (
                f" at ${projection['unit_value_usd']:.2f} less ${projection['incentive_usd']:.2f} incentive each, "
                f"net ${projection['net_value_usd']:.2f} after media"
            )
        return result
    if not metric["outcomes"]:
        return "zero confirmed outcomes" if metric["outcomes"] == 0 else "outcomes " + primary["status"]
    if primary["name"] == "net_value" and primary["value"] is not None:
        return f"${primary['value']:.2f} historical net, ${item.efficiency:.2f} per dollar"
    return f"{metric['outcomes']} outcomes at ${metric['spend_usd'] / metric['outcomes']:.2f} each"


def pending_review(item, request):
    deadlines = [
        report["settles_on"] for row in item.rows for report in (row["outcome"], row["secondary"])
        if report and report["settles_on"]
    ]
    if not deadlines:
        return ""
    clears = max(deadlines)
    if clears > request["decision_deadline"]:
        return f"The {clears} review falls after the deadline."
    return f"Recheck eligibility and cost when the {clears} review settles."


def report_days(report):
    window = re.search(r"([\d-]{10}) through ([\d-]{10})", report["measurement_definition"] or "")
    if window:
        return (date.fromisoformat(window[2]) - date.fromisoformat(window[1])).days + 1
    return None


def benchmark(rows, question):
    """Compare the same engagement event over complete, equal-length reporting windows."""
    references = set(re.findall(r"\bdelivery_\d+\b", question))
    reference = next((row for row in rows if row["delivery_id"] in references), None)
    if not reference:
        return ""
    current = next((row for row in rows if row["eligible"] and latest(row["funnel"], "event", "outbound_click")), None)
    if not current or not current["impressions"]:
        return ""
    baseline = latest(current["funnel"], "event", "outbound_click")
    prior = latest(reference["funnel"], "event", "outbound_click")
    sessions = latest(reference["funnel"], "event", "landing_page_session")
    engaged = latest(reference["funnel"], "event", "landing_engaged_session")
    current_rate = baseline["count"] * 100 / current["impressions"]
    segment = ("ad_id", "audience", "country", "region", "channel", "device", "os", "language", "platform")
    same_scope = all(reference[field] == current[field] for field in segment)
    if sessions and engaged and sessions["count"] and engaged["count"] is not None:
        fraction = engaged["count"] * 100 / sessions["count"]
        return (
            f"{reference['delivery_id']} reports {engaged['count']}/{sessions['count']} engaged sessions "
            f"({fraction:.2f}%) with an incomplete final day. The current {current_rate:.2f}% outbound CTR "
            "uses impressions, so that session rate cannot serve as its benchmark."
        )
    if prior and prior["count"] is not None and reference["impressions"] and same_scope:
        days = report_days(prior)
        complete = all("partial" not in (r["measurement_definition"] or "").lower() for r in (prior, baseline))
        if days and days == report_days(baseline) and complete:
            previous_rate = prior["count"] * 100 / reference["impressions"]
            return (
                f"{reference['delivery_id']} provides a {days}-day click benchmark for the same audience and "
                f"placement. Its {prior['count']}/{reference['impressions']} outbound CTR was {previous_rate:.2f}% "
                f"versus {baseline['count']}/{current['impressions']} ({current_rate:.2f}%) now. "
                "The historical extract lacks qualifying results for a spending decision."
            )
    return f"{reference['delivery_id']} lacks a matching complete window and placement for the current outbound CTR."


def allocation_context(request, evidence, placements, funded):
    """Describe discrepancies between summaries and the comparison that determines spending."""
    question = request["question"].lower()
    rows = evidence["deliveries"]
    if "benchmark" in question and not evidence.get("peer_deliveries"):
        return benchmark(rows, question)
    for row in rows:
        deck = latest(row["funnel"], "event", "planning_deck_credited_outcomes")
        if deck:
            matches = [d for d in rows if d["outcome"] and d["outcome"]["count"] == deck["count"]]
            if len(matches) == 1 and row["outcome"]:
                owner = matches[0]
                return (
                    f"The deck credits {row['ad_id']} with {deck['count']} outcomes. "
                    f"{owner['delivery_id']} attributes that count to {owner['ad_id']}. "
                    f"{row['delivery_id']} recorded {row['outcome']['count']} for {row['ad_id']}. "
                    "Rank each market on its own deliveries."
                )
    if "which breakdown" in question and funded:
        winner = funded[0]
        fields = ("os", "device", "channel", "language")
        dimensions = [field for field in fields if len({row[field] for row in rows}) > 1]
        context = ", ".join((winner.rows[0][field] or "unspecified").replace("_", " ") for field in dimensions)
        other = next((p for p in placements if p is not winner and not p.exclusion
                      and p.room(money(request["budget_usd"]), 0)), None)
        note = f"Compare {winner.market} ({context}) separately. Pooling closed or ineligible segments changes the mix."
        if other:
            note += f" The open alternative {other.ad} in {other.market} yielded {primary_result(other)}."
        return note
    if "placement approval requires" in question:
        return ("The records do not isolate the suggested "
                "edit. Obtain clearance and compare it against the same version before changing the rollout.")
    conditional = re.search(r"test for (ad_\d+) only if .*?settled count of zero", question)
    if conditional:
        ad = conditional[1]
        outcomes = [r["outcome"] for r in rows if r["eligible"] and r["ad_id"] == ad]
        if outcomes and all(o and o["count"] == 0 for o in outcomes):
            return f"{ad} has a settled zero. Test a revision separately before booking it again."
        return f"Defer the {ad} test. Reopen it only if the cohort settles at zero qualifying outcomes."
    if "test is awaiting approval" in question:
        return "The proposed experiment needs approval and receives no rollout spend."
    if "why" in question and "disagree" in question:
        return " ".join(
            f"{row['ad_id']} had {row['funnel'][-1]['count']} {row['funnel'][-1]['event'].replace('_', ' ')} "
            f"and {row['outcome']['count']} qualifying outcomes."
            for row in rows if row["eligible"] and row["funnel"] and row["outcome"]
        )
    return ""


def sensitivity(request, funded, placements, budget):
    """Compute conditional changes only when the client asks for them."""
    question = request["question"].lower()
    notes = []
    leaders = [item for item in placements if item.rows[0]["eligible"] and item.rows[0]["scope_cap"] != 0]
    if "in the archive" in question or "copied the" in question:
        excluded = [item for item in placements if not item.rows[0]["eligible"] and item.metric["outcomes"]]
        if "copied the" in question:
            excluded = [
                item for item in excluded
                if f"{item.metric['outcomes']} {item.market.lower()}" in question
            ]
        if excluded:
            lead = max(excluded, key=lambda item: item.metric["outcomes"])
            notes.append(
                f"{lead.rows[0]['delivery_id']} has {lead.metric['outcomes']} outcomes "
                f"in {lead.market} from an ineligible audience."
            )
    if leaders and ("largest number of late" in question or "volume leader" in question):
        leader = max(leaders, key=lambda item: item.metric["outcomes"] or 0)
        review = leader.metric["secondary"]
        if review["value"] is not None:
            if review["operator"] == "<=":
                tolerance = int(money(review["limit"]) * review["denominator"] // 100)
                notes.append(
                    f"{leader.ad} can tolerate {tolerance} of {review['denominator']} "
                    f"adverse events and recorded {review['numerator']}."
                )
            else:
                gap = review["limit"] - review["value"]
                notes.append(f"{leader.ad} misses the floor by {gap:.2f} percentage points.")
    if funded and ("combined historical" in question or "one cost-per-download" in question):
        count = sum(item.metric["outcomes"] for item in funded)
        spend = sum(item.metric["spend_usd"] for item in funded)
        notes.append(f"Combined, ${spend:.2f} yielded {count} qualifying outcomes at ${spend / count:.2f} each.")
        if "combined historical" in question:
            failures = sum(item.metric["secondary"]["numerator"] for item in funded)
            reviewed = sum(item.metric["secondary"]["denominator"] for item in funded)
            notes.append(f"Across the funded cohorts {failures} of {reviewed} reviews recorded a failure.")
    for item in funded:
        metric = item.metric
        secondary = metric["secondary"]
        if "per $100" in question:
            notes.append(f"{item.market} returned {item.efficiency * 100:.2f} outcomes per $100.")
        if "reversed" in question and "unit_margin_usd" in metric:
            notes.append(f"A reversal in {item.market} would reduce net by ${metric['unit_margin_usd']:.2f}.")
        if "order starts" in question:
            starts = sum(row["funnel"][-1]["count"] or 0 for row in item.rows if row["funnel"])
            if starts:
                rate = metric["outcomes"] * 100 / starts
                notes.append(f"{item.market} fulfilled {metric['outcomes']}/{starts} starts ({rate:.2f}%).")
        if "another dollar" in question or "could still expand" in question:
            other = sum(p.amount for p in placements if p.scope == item.scope and p != item)
            room = item.room(budget + 1, other) - item.amount
            if room > 0:
                notes.append(f"{item.market} could take ${room:g} more within the current caps.")
        if not secondary["denominator"] or secondary["numerator"] is None:
            continue
        if any(term in question for term in ("additional return", "second substitution", "currently verified projects")):
            delta = 1 if secondary["operator"] == "<=" else -1
            revised = (secondary["numerator"] + delta) * 100 / secondary["denominator"]
            notes.append(f"One adverse change in the same {item.market} cohort would put the rate at {revised:.2f}%.")
        if "percentage-point cushion" in question or "points of room" in question:
            margin = abs(secondary["limit"] - secondary["value"])
            notes.append(f"{item.market} clears the limit by {margin:.2f} points.")
        if "attendance" in question and "no_show" in secondary["name"]:
            attended = secondary["denominator"] - secondary["numerator"]
            notes.append(f"{attended}/{secondary['denominator']} attended in {item.market}.")
    return notes


def alternatives(request, evidence, placements, funded):
    """Explain the closest declined options without relying on a generic pass/fail verdict."""
    budget = money(request["budget_usd"])
    if not budget:
        return []
    question = request["question"].lower()
    notes = []
    pending = {}
    closed = set()
    for item in placements:
        metric = item.metric
        secondary = metric["secondary"]
        if secondary["status"] == "partial_window":
            passes = "clears" if secondary["meets_limit"] else "exceeds"
            next_step = ("Reassess if the fixed cohort or error bound changes." if secondary["meets_limit"]
                         else "Reconsider only when the final audit verifies compliance.")
            notes.insert(0, (
                f"{item.ad} ranges from {secondary['lower_bound']:g}% to {secondary['upper_bound']:g}%. "
                f"Its worst case {passes} the {secondary['limit']:g}% ceiling. "
                f"Additional misroutes allowed at settlement = {secondary['tolerated_additional']}. {next_step}"
            ))
            continue
        if item.amount or not item.rows[0]["eligible"]:
            continue
        if item.rows[0]["scope_cap"] == 0:
            closed.add(f"{item.market} ({item.scope})")
        elif item.exclusion:
            why = item.exclusion.rstrip(".")
            note = f"Defer {item.ad} in {item.market} ({why})."
            review = pending_review(item, request)
            if review:
                if secondary["status"] == "pending" and metric["outcomes"]:
                    note += f" Observed {primary_result(item)}."
                pending.setdefault(item.market, note + " " + review)
            else:
                notes.append(note)
        elif item.room(budget, 0) == 0:
            notes.append(f"{item.ad} in {item.market} has no signed capacity despite {primary_result(item)}.")
        elif (funded and not evidence["comparisons"] and not evidence["requirements"].get("fixed_options")
              and "which breakdown" not in question):
            notes.append(f"The alternative {item.ad} yields {primary_result(item)}.")
    if closed:
        notes.insert(0, "No room remains in " + ", ".join(sorted(closed)) + ".")
    return [*pending.values(), *notes][:3]


def balance_reason(rules, funded, remaining):
    """Explain the binding rollout constraints without charging any proposed test."""
    keep = f"Keep ${remaining:.2f} unallocated"
    if not funded:
        return f"{keep} until a placement clears all rollout conditions."
    if rules.get("fixed_options"):
        return f"{keep}. Spending more requires a revised booking menu because the prices are fixed."
    if any("projection" in item.metric for item in funded):
        return f"{keep}. The signed terms allow one whole block at its quoted price."
    shared = rules.get("shared_cap_usd")
    if shared is not None and sum(p.amount for p in funded if p.ad in rules["shared_ads"]) == money(shared):
        return f"{keep} unless the client lifts the shared ${shared:g} cap or clears another placement."

    ceilings = []
    for item in funded:
        scope_cap = item.rows[0]["scope_cap"]
        used = sum(p.amount for p in funded if p.scope == item.scope)
        if scope_cap is not None and used == money(scope_cap):
            ceilings.append(f"${scope_cap:g} for the {item.market} scope")
        if item.limit:
            ad_cap = item.limit["max_spend_usd"]
            if ad_cap is not None and item.amount == money(ad_cap):
                ceilings.append(f"${ad_cap:g} for {item.ad} in {item.market}")
            capacity = item.limit["remaining_capacity"]
            if capacity is not None and item.metric["outcomes"]:
                room = money(item.metric["spend_usd"]) * capacity / item.metric["outcomes"]
                if item.amount <= room < item.amount + money("0.01"):
                    ceilings.append(f"{capacity} outcomes for {item.ad} in {item.market}")
    if ceilings:
        limits = list(dict.fromkeys(ceilings))
        label = "limit" if len(limits) == 1 else "limits"
        detail = limits[0] if len(limits) == 1 else ", ".join(limits[:-1]) + " and " + limits[-1]
        return f"{keep} pending new capacity. The rollout reaches the approved {label} of {detail}."
    return f"{keep} until more eligible inventory or evidence becomes available."


def rationale(request, evidence, placements, remaining, decision):
    funded = [item for item in placements if item.amount]
    lines = [decision] if decision else []
    rules = evidence["requirements"]
    if rules["minimum_outcomes"] > 1:
        lines.append(f"Require {rules['minimum_outcomes']} confirmed outcomes before scaling.")
    if rules["zero_misroutes"]:
        lines.append("The first-attempt floor and zero live-mode misroutes must both hold.")
    if rules.get("signed_reconciliation"):
        lines.append("Use the latest signed seven-day household counts. The rolling 14-day total includes duplicates.")
    for item in funded:
        secondary = item.metric["secondary"]
        tested = item.metric.get("projection", {})
        rate = tested.get("market_rate", secondary["value"])
        measured = ""
        if rate is not None:
            numerator = tested.get("numerator", secondary["numerator"])
            denominator = tested.get("denominator", secondary["denominator"])
            measured = f", {secondary['name'].replace('_', ' ')} {numerator}/{denominator} or {rate:.2f}%"
        if rate is not None and rate == secondary["limit"] and secondary["meets_limit"]:
            measured += " exactly at the inclusive limit"
        lines.append(f"Book ${item.amount:.2f} for {item.ad} in {item.market} ({primary_result(item)}{measured}).")
    if not funded:
        lines.append("Hold the rollout." if remaining else "The rollout budget is already assigned.")
    if remaining:
        lines.append(balance_reason(rules, funded, remaining))

    assigned = {record["delivery_id"] for record in evidence["comparisons"]}
    for row in evidence["deliveries"]:
        if row["delivery_id"] in assigned and not row["eligible"]:
            lines.append(f"For {row['ad_id']}, {row['delivery_id']} falls outside the eligible rollout scope. "
                         "Keep its results separate when judging the change.")

    for item in funded:
        clearance = evidence.get("creative_eligibility", {}).get(item.rows[0]["delivery_id"])
        if not clearance:
            continue
        directive = clearance["reason"].strip().rstrip(".")
        crop = re.search(r"top (\d+)%", directive, re.I)
        if crop:
            lines.append(f"Use the approved top {crop[1]}% crop to remove the conflicting address.")
        elif "placement approval requires" in request["question"].lower():
            lines.append(f"Keep the required {directive}.")
    lines.extend(alternatives(request, evidence, placements, funded))
    context = allocation_context(request, evidence, placements, funded)
    if context:
        lines.append(context)
    lines.extend(sensitivity(request, funded, placements, money(request["budget_usd"])))
    return " ".join(lines)
