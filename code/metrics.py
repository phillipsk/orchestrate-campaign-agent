"""Financial and reporting calculations shared by placement and arm analysis."""

import operator
import re
from decimal import Decimal

from evidence import latest, requirements


COMPARATORS = {"<=": operator.le, ">=": operator.ge, "<": operator.lt, ">": operator.gt}


def money(amount):
    return Decimal(str(amount))


def report_status(reports, field):
    if any(row is None or (row[field] is None and not row["settles_on"]) for row in reports):
        return "unavailable"
    if any(row[field] is None for row in reports):
        return "pending"
    return "confirmed"


def guardrail(reports, request, rules):
    status = report_status(reports, "numerator")
    denominator = sum(row["denominator"] or 0 for row in reports if row)
    numerator = sum(row["numerator"] for row in reports) if status == "confirmed" else None
    limit = money(request["secondary_limit_pct"])
    op = request["secondary_operator"]
    result = {
        "name": request["secondary_metric"], "unit": "percent", "operator": op,
        "limit": float(limit), "status": status, "value": None, "meets_limit": None,
        "numerator": numerator, "denominator": denominator or None,
    }
    if status == "confirmed" and denominator:
        result["value"] = numerator * 100 / denominator
        result["meets_limit"] = COMPARATORS[op](numerator * 100, limit * denominator)
    elif status == "confirmed":
        result["status"] = "unavailable"

    # A fixed denominator and a maximum error per unresolved audit permit a conservative bound.
    audit = rules["misroute_audit"]
    if status == "pending" and audit and denominator == audit["total"] and op == "<=":
        known = audit["known"]
        unresolved = denominator - audit["adjudicated"]
        worst = known + unresolved
        result.update(
            status="partial_window", lower_bound=known * 100 / denominator,
            upper_bound=worst * 100 / denominator,
            tolerated_additional=max(0, int(limit * denominator // 100) - known),
            meets_limit=worst * 100 <= limit * denominator,
        )
    return result


def measure(rows, request, limit=None, rules=None):
    """Use summed counts and dollars, never averages of per-delivery percentages."""
    rules = rules or requirements(request)
    reports = [row["outcome"] for row in rows]
    status = report_status(reports, "count")
    spend = sum(money(row["spend_usd"]) for row in rows)
    count = sum(row["count"] for row in reports) if status == "confirmed" else None
    secondary = guardrail([row["secondary"] for row in rows], request, rules)
    objective = request["objective"]
    primary = {
        "name": objective, "value": None, "status": status,
        "unit": "count" if objective == "max_confirmed_outcomes" else "USD",
    }
    result = {
        "primary": primary, "secondary": secondary, "spend_usd": float(spend), "outcomes": count,
        "qualifying_outcomes": count, "delivery_ids": [row["delivery_id"] for row in rows],
    }
    if rules["zero_misroutes"]:
        audits = [latest(row["secondary_reports"], "metric", "live_mode_misrouting_rate") for row in rows]
        result["routing_audit_passes"] = all(
            report and report["denominator"] and report["numerator"] == 0 for report in audits
        )
    if status != "confirmed":
        return result

    reason = limit["reason"] if limit else ""
    contribution = re.search(r"contribution is \$(\d+(?:\.\d+)?) per qualifying order", reason, re.I)
    indivisible = "indivisible booking" in reason.lower() or contribution
    if indivisible and spend > 0:
        price = money(limit["max_spend_usd"])
        projected = int(price * count // spend)
        projection = {"price_usd": float(price), "outcomes": projected, "status": "projected"}
        value = projected
        if contribution:
            unit = money(contribution[1])
            incentive = money(request["incentive_cost_usd"] or 0)
            value = float(projected * (unit - incentive) - price)
            projection.update(unit_value_usd=float(unit), incentive_usd=float(incentive), net_value_usd=value)
        result["projection"] = projection
        primary.update(value=value, status="projected")
    elif objective == "net_value":
        price = request["outcome_value_usd"] or rules["unit_values"].get(rows[0]["ad_id"])
        if price is not None and price != "":
            margin = money(price) - money(request["incentive_cost_usd"] or 0)
            primary["value"] = float(count * margin - spend)
            result["unit_margin_usd"] = float(margin)
    elif objective == "max_confirmed_outcomes":
        primary["value"] = count
    elif count:
        primary["value"] = float(spend / count)
    if primary["value"] is None:
        primary["status"] = "unavailable"
    return result
