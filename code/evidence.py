"""Resolve the request's signed terms and retrieve point-in-time evidence."""

import re
import sqlite3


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


def requirements(request):
    """Read contract values from the dated account note, including coordinated price lists."""
    text = request["question"]
    minimum = re.search(r"at least (\d+) confirmed outcomes", text, re.I)
    shared = re.search(r"shared cap covers ([^.]+?) together", text, re.I)
    caps = re.findall(r"shared cap published and effective on ([\d-]+) (?:is|was) \$([\d.]+)", text, re.I)
    current = max(((date, value) for date, value in caps if date <= request["as_of"]), default=None)
    values = {}
    terms = re.findall(r"contribution terms published and effective on ([\d-]+) are (.+?)(?:\.\s|$)", text, re.I)
    for date, clause in sorted(terms):
        if date <= request["as_of"]:
            for amount, ad in re.findall(r"\$(\d+(?:\.\d+)?) (?:per qualifying unit )?for (ad_\d+)", clause):
                values[ad] = float(amount)
    market_limit = re.search(r"([\d.]+)% [\w -]+ cap in every funded market", text, re.I)
    cohort = re.search(r"fixed (\d+)-\w+ cohort:\s*(\d+) have been adjudicated", text, re.I)
    known = re.search(r"audit handoff records (\d+) misroutes?", text, re.I)
    audit = None
    if cohort and known and "worst-case" in text.lower():
        audit = {"total": int(cohort[1]), "adjudicated": int(cohort[2]), "known": int(known[1])}
    return {
        "minimum_outcomes": int(minimum[1]) if minimum else 1,
        "shared_ads": re.findall(r"ad_\d+", shared[1]) if shared else [],
        "shared_cap_usd": float(current[1]) if current else None,
        "unit_values": values,
        "market_limit_pct": float(market_limit[1]) if market_limit else None,
        "misroute_audit": audit,
        "zero_misroutes": "zero live-mode misroutes" in text.lower(),
    }


def latest(reports, field, value):
    return next((row for row in reversed(reports) if row[field] == value), None)


def attach_reports(connection, request, delivery):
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
    if "signed seven-day reconciliation" in request["question"].lower():
        outcomes = [
            row for row in outcomes
            if "signed seven-day reconciliation" in (row["measurement_definition"] or "").lower()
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
            clients.append(attach_reports(connection, request, row))
        elif row["delivery_id"] in references or row["brand"].casefold() in request["question"].casefold():
            peers.append(attach_reports(connection, request, row))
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
        "brief": briefs.get(request["campaign_id"]), "requirements": requirements(request),
        "deliveries": clients, "peer_deliveries": peers,
        "comparisons": [dict(row) for row in comparisons],
        "limits": limits, "active_limits": list(active.values()),
    }
