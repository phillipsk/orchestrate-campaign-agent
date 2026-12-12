"""Read the official inputs independently of the planner and check the trace against them."""

import csv
import re
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path


def grouped(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[row[key]].append(row)
    return groups


def latest_limits(limits):
    ordered = sorted(limits, key=lambda row: (row["effective_on"], row["reported_on"], row["limit_id"]))
    return {(item["scope_id"], item["ad_id"]): item for item in ordered}


class AuditDataset:
    """Index the small source tables once for the full run. All connections are read-only."""

    def __init__(self, path):
        self.path = Path(path)
        self.requests = {}
        for filename in ("marketing_requests.csv", "sample_marketing_requests.csv"):
            source = self.path / filename
            if source.exists():
                with source.open(encoding="utf-8", newline="") as handle:
                    self.requests.update((r["case_id"], r) for r in csv.DictReader(handle))
        self.briefs = {}
        for source in (self.path / "campaign_briefs").glob("*.md"):
            text = source.read_text(encoding="utf-8")
            campaign = re.search(r"Campaign ID[^\n]*?(campaign_\d+)", text)
            if campaign:
                self.briefs[campaign[1]] = {"source": source.name, "text": text}

        def read(name):
            uri = (self.path / (name + ".sqlite")).resolve().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as database:
                database.row_factory = sqlite3.Row
                return [dict(row) for row in database.execute(f"SELECT * FROM {name}")]

        scopes = {row["scope_id"]: row for row in read("case_scopes")}
        ads = {row["ad_id"]: row for row in read("ads")}
        self.cases = defaultdict(list)
        self.peers = defaultdict(dict)
        for delivery in read("delivery_report"):
            scope, ad = scopes[delivery["scope_id"]], ads[delivery["ad_id"]]
            row = {**scope, **ad, **delivery, "scope_cap": scope["max_spend_usd"]}
            if ad["ad_source"] == "campaign":
                self.cases[scope["case_id"]].append(row)
            else:
                self.peers[ad["campaign_id"]][delivery["delivery_id"]] = row
        self.reports = {
            "outcome_reports": grouped(read("outcome_reports"), "delivery_id"),
            "secondary_reports": grouped(read("secondary_reports"), "delivery_id"),
            "segments": grouped(read("video_segment_metrics"), "delivery_id"),
        }
        self.limits = defaultdict(list)
        for limit in read("ad_limits"):
            self.limits[scopes[limit["scope_id"]]["case_id"]].append(limit)
        self.tests = grouped(read("ab_tests"), "comparison_id")

    def case(self, request):
        case_id, campaign = request["case_id"], request["campaign_id"]
        cutoff = request["as_of"]
        rows = [row for row in self.cases[case_id]
                if row["delivery_date"] <= cutoff and row["campaign_id"] == campaign]
        ids = {row["delivery_id"] for row in rows}
        comparisons = [
            row for test in self.tests.values()
            if all(item["delivery_id"] in ids and item["reported_on"] <= cutoff for item in test)
            for row in test
        ]
        limits = [limit for limit in self.limits[case_id]
                  if max(limit["reported_on"], limit["effective_on"]) <= cutoff]
        return {
            "brief": self.briefs.get(campaign),
            "deliveries": [self.snapshot(row, request) for row in rows],
            "comparisons": comparisons,
            "limits": limits,
        }

    def snapshot(self, delivery, request):
        row = delivery.copy()
        for name, table in self.reports.items():
            row[name] = sorted(
                (r for r in table[delivery["delivery_id"]] if r["reported_on"] <= request["as_of"]),
                key=lambda r: r["reported_on"],
            )
        outcomes = [r for r in row["outcome_reports"] if r["stage"] == "outcome"
                    and r["event"] == request["success_event"]]
        # A later dashboard refresh cannot supersede a required signed series.
        question = request["question"].lower()
        if (re.search(r"\bsigned\b", question) and "reconcil" in question
                and re.search(r"\b(?:7|seven)\W+days?\b|\bweek(?:ly)?\b", question)):
            outcomes = [
                r for r in outcomes
                if re.search(r"\bsigned\b", r["measurement_definition"] or "", re.I)
                and re.search(r"\b(?:7|seven)\W+days?\b|\bweek(?:ly)?\b", r["measurement_definition"] or "", re.I)
                and "reconcil" in (r["measurement_definition"] or "").lower()
            ]
        secondary = [r for r in row["secondary_reports"] if r["metric"] == request["secondary_metric"]]
        row["outcome"] = outcomes[-1] if outcomes else None
        row["secondary"] = secondary[-1] if secondary else None
        return row

    def verify(self, request, evidence, source):
        if self.requests.get(request["case_id"]) != request or not source["brief"]:
            return False
        if source["brief"] != evidence.get("brief"):
            return False
        for name, key in (("limits", "limit_id"), ("comparisons", "delivery_id")):
            if sorted(evidence[name], key=lambda r: r[key]) != sorted(source[name], key=lambda r: r[key]):
                return False
        if latest_limits(source["limits"]) != latest_limits(evidence.get("active_limits", [])):
            return False
        expected = {row["delivery_id"]: row for row in source["deliveries"]}
        actual = {row["delivery_id"]: row for row in evidence["deliveries"]}
        if len(actual) != len(evidence["deliveries"]) or expected.keys() != actual.keys():
            return False
        for key, truth in expected.items():
            row = actual[key]
            if not self.matches(row, truth) or any(row[key] != truth[key] for key in ("outcome", "secondary")):
                return False
        for peer in evidence.get("peer_deliveries", []):
            row = self.peers[request["campaign_id"]].get(peer["delivery_id"])
            if not row or row["delivery_date"] > request["as_of"]:
                return False
            if not self.matches(peer, self.snapshot(row, request)):
                return False
            for key, reports in (("outcome", "outcome_reports"), ("secondary", "secondary_reports")):
                if peer[key] and peer[key] not in peer[reports]:
                    return False
        return True

    @staticmethod
    def matches(row, truth):
        fields = ("delivery_id", "scope_id", "ad_id", "delivery_date", "spend_usd", "ad_copy", "cta", "media_path",
                  "eligible", "scope_cap", "country", "region", "channel", "audience", "language", "age_band",
                  "platform", "device", "os", "ad_source", "campaign_id", "brand", "impressions", "clicks",
                  "interactions", "video_starts")
        if any(row.get(field) != truth[field] for field in fields):
            return False
        if sorted(row.get("funnel", []), key=lambda r: r["report_id"]) != sorted(
            (r for r in truth["outcome_reports"] if r["stage"] == "funnel"), key=lambda r: r["report_id"]
        ):
            return False
        for name, key in (("outcome_reports", "report_id"), ("secondary_reports", "report_id"),
                          ("segments", "segment_report_id")):
            if sorted(row.get(name, []), key=lambda r: r[key]) != sorted(truth[name], key=lambda r: r[key]):
                return False
        return True


def validate_references(request, evidence, plan):
    from explanation import citations, description
    from trials import trial_conclusion

    ids = {request["case_id"], request["campaign_id"], evidence["brief"]["source"]}
    ids.update(row["limit_id"] for row in evidence["limits"])
    ids.update(row["comparison_id"] for row in evidence["comparisons"])
    for row in evidence["deliveries"] + evidence.get("peer_deliveries", []):
        ids.update([row["delivery_id"], row["ad_id"], row["scope_id"], row["media_path"]])
        ids.update(row["media_path"].splitlines())
        for name in ("outcome_reports", "secondary_reports", "segments"):
            ids.update(r.get("report_id") or r.get("segment_report_id") for r in row.get(name, []))
        for key in ("outcome", "secondary"):
            if row.get(key):
                ids.add(row[key]["report_id"])
    refs = plan["evidence_refs_json"]
    cited = {item["source_id"] for item in refs}
    if not refs or not all(cited) or not cited <= ids or not all(item["detail"].strip() for item in refs):
        return False
    # AuditDataset.verify ties these rows and the selected reports to the
    # source files. Rebuild the dated terms here, even on a complete hold.
    active = list(latest_limits(evidence["limits"]).values())
    live = bool(re.search(r"\b(?:zero|no|0) live[ -]mode misroutes?", request["question"], re.I))
    base = citations(request, {**evidence, "active_limits": active, "requirements": {"zero_misroutes": live}})
    required = {request["case_id"], request["campaign_id"], *(limit["limit_id"] for limit in active)}
    named = set(re.findall(r"\bdelivery_\d+\b", request["question"]))
    involved = named | {r["delivery_id"] for r in evidence["comparisons"]}
    funded = {(a["scope"]["scope_id"], a["ad_variant_id"]) for a in plan["allocations_json"]}
    protected = required | {limit["limit_id"] for limit in evidence["limits"]}
    allowed = set(base.items())
    # Signed quotes and the request can carry a second, derived assessment.
    # The scheduling check independently verifies the terms and conclusion.
    for test in plan["comparisons_json"]:
        if test["status"] == "proposed" and (detail := trial_conclusion(test)):
            allowed.add((test.get("quote_id", request["case_id"]), detail))
    for row in evidence["deliveries"]:
        delivery = row["delivery_id"]
        protected.update((delivery, row["scope_id"]))
        if delivery in evidence.get("creative_eligibility", {}):
            # An ad may also have independent copy or CTA references.
            required.add(row["ad_id"])
        for report in row["outcome_reports"] + row["secondary_reports"]:
            key = report["report_id"]
            protected.add(key)
            if key not in base:
                allowed.add((key, description(report)))
            if (report.get("stage") == "funnel" and report.get("measurement_definition")
                    and any(r.get("benchmark_use") == "descriptive" and delivery in r["detail"] for r in refs)):
                allowed.add((key, f"Same engagement definition and dates. {report['measurement_definition']}"))
        # Decisions cover eligible alternatives, including vetoes, as well
        # as both sides of a trial. Incidental off-scope reports are optional.
        if row["eligible"] or delivery in involved or (row["scope_id"], row["ad_id"]) in funded:
            required.update((delivery, row["scope_id"]))
            required.update(row[k]["report_id"] for k in ("outcome", "secondary") if row[k])
            if live:
                audits = [r for r in row["secondary_reports"] if r["metric"] == "live_mode_misrouting_rate"]
                if audits:
                    required.add(max(audits, key=lambda r: (r["reported_on"], r["report_id"]))["report_id"])
    details = {(r["source_id"], r["detail"]) for r in refs}
    return (named <= cited and all((k, base.get(k)) in details for k in required)
            and all((k, detail) in allowed for k, detail in details if k in protected))


def benchmark_evidence(request, evidence, plan):
    """Check the cited extract and the denominator behind any claimed engagement benchmark."""
    refs = re.findall(r"\bdelivery_\d+\b", request["question"])
    if not refs:
        return True
    peers = evidence.get("peer_deliveries", [])
    rows = evidence["deliveries"] + peers
    rationale = plan["rationale"]
    for ref in refs:
        row = next((r for r in rows if r["delivery_id"] == ref), None)
        if not row or ref not in rationale:
            return False
        if row["ad_source"] == "campaign" and "peer creative" in request["question"]:
            if not any(r["delivery_id"] in rationale for r in peers):
                return False
            continue
        reports = {r["event"]: r for r in row["funnel"]}
        if "landing_engaged_session" in reports:
            numerator = reports["landing_engaged_session"]["count"]
            denominator = reports["landing_page_session"]["count"]
            if "incomplete" not in rationale.lower():
                return False
        else:
            signal = reports.get("outbound_click") or reports.get("engagement_interaction")
            if not signal:
                return False
            numerator, denominator = signal["count"], row["impressions"]
            if row["ad_source"] == "peer":
                aligned = any(
                    d["eligible"] and all(d[k] == row[k] for k in ("region", "audience", "channel", "language"))
                    and any(f["event"] == signal["event"]
                            and f["measurement_definition"] == signal["measurement_definition"] for f in d["funnel"])
                    for d in evidence["deliveries"]
                )
                if not aligned and "aligned rate" in rationale.lower():
                    return False
        if not denominator or f"{numerator}/{denominator}" not in rationale:
            return False
        if f"{100 * numerator / denominator:.2f}%" not in rationale:
            return False
    return True
