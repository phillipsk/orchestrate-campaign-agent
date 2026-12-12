"""Resolve the request's signed terms and retrieve point-in-time evidence."""

import re
import sqlite3
from typing import TypedDict


DATABASES = (
    "ads", "delivery_report", "outcome_reports", "secondary_reports",
    "case_scopes", "ad_limits", "ab_tests", "video_segment_metrics",
)


def open_dataset(dataset):
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    for name in DATABASES:
        path = (dataset / f"{name}.sqlite").resolve()
        connection.execute(f"ATTACH DATABASE ? AS {name}", (path.as_uri() + "?mode=ro",))
    return connection


class Terms(TypedDict):
    minimum_outcomes: int
    shared_ads: list[str]
    shared_cap_usd: float | None
    unit_values: dict[str, float]
    market_limit_pct: float | None
    misroute_audit: dict[str, int] | None
    zero_misroutes: bool
    signed_reconciliation: bool
    fixed_options: bool
    unresolved: str


def _shared_budget(sentences, cutoff):
    """Read a group and its dated revisions. A budget or a test price elsewhere is unrelated."""
    group = re.compile(
        r"\b(?:(?:shared|combined|joint|pooled|aggregate)|share (?:one|a)) "
        r"(?:(?:spending|spend|budget) )?(?:cap|limit|ceiling)\b"
    )
    revision = re.compile(
        r"(?:(?:it |(?:this|the) (?:cap|limit|ceiling) )?(?:effective|revised|updated)\b"
        r"|as of \d{4}-\d\d-\d\d,? (?:it|(?:this|the) (?:cap|limit|ceiling))\b)"
    )
    ads, revisions = [], []
    found = False
    for sentence in sentences:
        if group.search(sentence):
            found = True
            ads.extend(re.findall(r"\bad_\d+\b", sentence))
        elif not (found and revision.match(sentence)):
            continue
        # Accept either date-before-price or price-before-date lists. Keep the
        # order of the pairs, then choose by date, never by price or text order.
        dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", sentence)
        prices = re.findall(r"\$(\d+(?:\.\d+)?)", sentence)
        if len(prices) != len(dates) or (not dates and revision.match(sentence)):
            return [], None, "shared ceiling has ambiguous effective dates or prices"
        revisions.extend((day, float(value)) for day, value in zip(dates, prices) if day <= cutoff)
    if not found:
        return [], None, ""
    members = list(dict.fromkeys(ads))
    current = max((day for day, _ in revisions), default=None)
    amounts = {value for day, value in revisions if day == current}
    if len(members) < 2 or len(amounts) != 1:
        return members, None, "shared ceiling lacks a unique current amount or group"
    return members, amounts.pop(), ""


def _routing_bound(text):
    # A request for a worst case is insufficient. Establish the actual bound
    # from a fixed denominator and an explicit one-error-per-open-record rule.
    cohort = re.search(r"fixed (\d+)[ -](\w+) cohort[: ,]+(\d+) (?:have been |were |are )?adjudicated", text)
    known = re.search(r"(\d+) misroutes? among (?:the )?(\d+)", text)
    bound = re.search(r"(?:worst[ -]case|maximum|upper bound|least favorable|highest possible) [^.]*?rate", text)
    # A negated certification or a changed denominator invalidates the ceiling.
    guarantee = re.search(
        r"\b(?:confirmed|certified|verified|guaranteed) (?:that )?(?:each|every) unresolved (\w+) "
        r"can add (?:at most|no more than) (?:one|1) misroute\b[^.]*?"
        r"denominator (?:stays|remains|is fixed at) (\d+)\b", text)
    if not (cohort and known and bound and guarantee and cohort[2] == guarantee[1]):
        return None
    clause = text[text.rfind(".", 0, guarantee.start()) + 1:guarantee.end()]
    if re.search(r"\b(?:not|never|cannot|unconfirmed|uncertain|withdrawn|may|might|possibly|could)\b|n['’]t\b", clause):
        return None
    total, resolved = int(cohort[1]), int(cohort[3])
    count, reviewed = map(int, known.groups())
    if 0 <= count <= resolved == reviewed <= total and total > 0 and total == int(guarantee[2]):
        return {"total": total, "adjudicated": resolved, "known": count}
    return None


def _signed_week(text):
    return bool(re.search(r"\bsigned\b", text)
                and re.search(r"\breconcil\w*\b", text)
                and re.search(r"\b(?:(?:seven|7)[ -]days?|(?:one[ -])?week(?:ly)?)\b", text))


def requirements(request) -> Terms:
    """Extract dated commercial terms separately from rollout and experiment prices."""
    text = request["question"].casefold().replace("‑", "-")
    sentences = re.split(r"(?<=[.!?])\s+", text)
    minimum = re.search(r"(?:at least|minimum of|no fewer than) (\d+) confirmed outcomes", text)
    members, cap, unresolved = _shared_budget(sentences, request["as_of"])
    values = {}
    terms = re.findall(r"contribution terms published and effective on (\d{4}-\d{2}-\d{2}) are (.+?)(?:[.;]\s|$)", text)
    for date, clause in sorted(terms):
        if date <= request["as_of"]:
            for amount, ad in re.findall(r"\$(\d+(?:\.\d+)?) (?:per qualifying unit )?for (ad_\d+)", clause):
                values[ad] = float(amount)
    fixed = bool(re.search(r"fixed booking options|booking options .*cannot be prorated|bundle overlaps", text))
    market_limit = None
    if fixed:
        for sentence in sentences:
            local = re.search(r"\b(?:every|each|per|any|no)[ -](?:\w+ )?market\b", sentence)
            rates = re.findall(r"(\d+(?:\.\d+)?)\s*%", sentence)
            if local or (rates and re.search(r"\bmarkets?\b", sentence)):
                if not local or len(rates) != 1 or market_limit is not None:
                    unresolved = "market-specific limit is ambiguous"
                else:
                    market_limit = float(rates[0])
    return {
        "minimum_outcomes": int(minimum[1]) if minimum else 1,
        "shared_ads": members, "shared_cap_usd": cap, "unit_values": values,
        "market_limit_pct": market_limit,
        "misroute_audit": _routing_bound(text),
        "zero_misroutes": bool(re.search(r"\b(?:zero|no|0) live[ -]mode misroutes?", text)),
        "signed_reconciliation": any(_signed_week(sentence) for sentence in sentences),
        "fixed_options": fixed, "unresolved": unresolved,
    }


def latest(reports, field, value):
    return next((row for row in reversed(reports) if row[field] == value), None)


def attach_reports(connection, request, delivery, rules):
    args = delivery["delivery_id"], request["as_of"]
    history = [dict(row) for row in connection.execute("""
        SELECT * FROM outcome_reports WHERE delivery_id = ? AND reported_on <= ?
        ORDER BY reported_on, report_id
    """, args)]
    audits = [dict(row) for row in connection.execute("""
        SELECT * FROM secondary_reports WHERE delivery_id = ? AND reported_on <= ?
        ORDER BY reported_on, report_id
    """, args)]
    segments = [dict(row) for row in connection.execute("""
        SELECT * FROM video_segment_metrics WHERE delivery_id = ? AND reported_on <= ?
        ORDER BY segment_start_ms, segment_end_ms, reported_on
    """, args)]
    outcomes = [row for row in history if row["stage"] == "outcome"]
    if rules["signed_reconciliation"]:
        outcomes = [
            row for row in outcomes
            if _signed_week((row["measurement_definition"] or "").casefold())
        ]
    if delivery["ad_source"] == "peer":
        outcome = outcomes[-1] if outcomes else None
        secondary = audits[-1] if audits else None
    else:
        outcome = latest(outcomes, "event", request["success_event"])
        secondary = latest(audits, "metric", request["secondary_metric"])
    return {
        **dict(delivery), "outcome": outcome, "secondary": secondary, "outcome_reports": history,
        "secondary_reports": audits, "segments": segments,
        "funnel": [row for row in history if row["stage"] == "funnel"],
    }


def retrieve(connection, request, briefs):
    cutoff = request["as_of"]
    case = request["case_id"]
    # Restrict peer evidence to the cited extract or named peer. A peer is never a rollout candidate.
    references = set(re.findall(r"\bdelivery_\d+\b", request["question"]))
    rules = requirements(request)
    clients, peers = [], []
    rows = connection.execute("""
        SELECT d.*, s.eligible, s.max_spend_usd AS scope_cap, s.country, s.region, s.audience,
               s.channel, s.platform, s.device, s.os, s.language, s.age_band,
               a.ad_copy, a.cta, a.media_path, a.ad_source, a.brand, a.campaign_id
        FROM case_scopes s JOIN delivery_report d USING (scope_id)
        JOIN ads a USING (ad_id)
        WHERE a.campaign_id = ? AND d.delivery_date <= ?
          AND ((s.case_id = ? AND a.ad_source = 'campaign') OR a.ad_source = 'peer')
        ORDER BY d.delivery_id
    """, (request["campaign_id"], cutoff, case))
    for row in rows:
        if row["ad_source"] == "campaign":
            clients.append(attach_reports(connection, request, row, rules))
        elif row["delivery_id"] in references or row["brand"].casefold() in request["question"].casefold():
            peers.append(attach_reports(connection, request, row, rules))
    peers.sort(key=lambda row: row["delivery_id"] not in references)
    comparisons = connection.execute("""
        SELECT t.* FROM ab_tests t JOIN delivery_report d USING (delivery_id)
        WHERE t.comparison_id IN (
            SELECT relevant.comparison_id FROM ab_tests relevant
            JOIN delivery_report delivery USING (delivery_id)
            JOIN case_scopes scope USING (scope_id)
            WHERE scope.case_id = ?
        ) AND NOT EXISTS (
            SELECT 1 FROM ab_tests pending
            JOIN delivery_report delivery USING (delivery_id)
            WHERE pending.comparison_id = t.comparison_id
              AND (pending.reported_on > ? OR delivery.delivery_date > ?)
        )
        ORDER BY comparison_id, arm_id, delivery_id
    """, (case, cutoff, cutoff))
    limits = [dict(row) for row in connection.execute("""
        SELECT l.* FROM ad_limits l JOIN case_scopes s USING (scope_id)
        WHERE s.case_id = ? AND l.reported_on <= ? AND l.effective_on <= ?
        ORDER BY effective_on, reported_on, limit_id
    """, (case, cutoff, cutoff))]
    # Superseded provisional clearances remain in the trace but cannot constrain current spend.
    active = {(row["scope_id"], row["ad_id"]): row for row in limits}
    return {
        "brief": briefs.get(request["campaign_id"]), "requirements": rules,
        "deliveries": clients, "peer_deliveries": peers,
        "comparisons": [dict(row) for row in comparisons],
        "limits": limits, "active_limits": list(active.values()),
    }
