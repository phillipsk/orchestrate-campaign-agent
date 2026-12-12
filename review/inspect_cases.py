"""Read small slices of the supplied files before inspecting the planner's answer."""

import argparse
import csv
import json
from contextlib import closing
from pathlib import Path
import re
import sqlite3


ROOT = Path(__file__).resolve().parents[1]
TABLES = ("case_scopes", "delivery_report", "ads", "outcome_reports", "secondary_reports",
          "ab_tests", "ad_limits", "video_segment_metrics")
VIEWS = ("request", "ledger", "history", "terms", "arms", "copy", "segments", "plan", "worked")


def record_id(value):
    raw = value.removeprefix("case_")
    if not raw.isdecimal():
        raise argparse.ArgumentTypeError("Supply a case ID or number")
    return f"case_{int(raw):02d}"


def rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        yield from csv.DictReader(handle)


def db_open(dataset):
    # Independent joins. Do not import any planner code or remove post-cutoff evidence.
    db = sqlite3.connect(":memory:", uri=True)
    db.row_factory = sqlite3.Row
    for name in TABLES:
        uri = (dataset / f"{name}.sqlite").resolve().as_uri() + "?mode=ro"
        db.execute(f"ATTACH DATABASE ? AS {name}", (uri,))
    db.execute("PRAGMA query_only=ON")
    return db


def emit(kind, data):
    print(kind, json.dumps(dict(data), ensure_ascii=False, separators=(",", ":")))


def evidence(db, request, view, peers, only):
    case = request["case_id"]
    named = set(re.findall(r"\bdelivery_\d+\b", request["question"]))
    if view == "terms":
        for row in db.execute("""
            SELECT l.* FROM ad_limits l JOIN case_scopes s USING(scope_id)
            WHERE s.case_id=? ORDER BY scope_id,ad_id,effective_on,reported_on,limit_id
        """, (case,)):
            emit("limit", row)
        return

    found = set()
    for row in db.execute("""
        SELECT d.*, s.case_id, s.country, s.region, s.audience, s.platform, s.channel,
               s.language, s.device, s.os, s.age_band, s.eligible, s.max_spend_usd,
               a.campaign_id, a.brand, a.ad_source
        FROM delivery_report d JOIN case_scopes s USING(scope_id) JOIN ads a USING(ad_id)
        WHERE s.case_id=? OR (a.ad_source='peer' AND a.campaign_id=?)
        ORDER BY d.delivery_id
    """, (case, request["campaign_id"])):
        key = row["delivery_id"]
        if only and key not in only:
            continue
        if row["case_id"] != case and not peers and key not in named and key not in only:
            continue
        found.add(key)
        if view == "ledger":
            emit("named" if key in named else "delivery", row)
        elif view == "copy":
            emit(key, db.execute("SELECT * FROM ads WHERE ad_id=?", (row["ad_id"],)).fetchone())
        else:
            tables = {"history": ("outcome_reports", "secondary_reports"), "arms": ("ab_tests",),
                      "segments": ("video_segment_metrics",)}
            for table in tables[view]:
                for item in db.execute(f"SELECT * FROM {table} WHERE delivery_id=? ORDER BY reported_on,1", (key,)):
                    emit(table, item)
    missing = (only or named) - found
    if missing:
        print("Check delivery ownership outside this case or campaign:", ", ".join(sorted(missing)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=record_id, nargs="+")
    parser.add_argument("--view", choices=VIEWS, default="request")
    parser.add_argument("--field", action="append", default=[],
                        help="Only emit this plan or worked output column. Repeatable.")
    parser.add_argument("--peers", action="store_true", help="Add all peer deliveries in the campaign")
    parser.add_argument("--delivery", action="append", default=[], help="Restrict to a specific delivery ID. Repeatable.")
    parser.add_argument("--dataset", type=Path, default=ROOT / "dataset")
    parser.add_argument("--runs", type=Path, default=ROOT / "runs")
    args = parser.parse_args()
    data = args.dataset
    if args.view in {"request", "plan", "worked", "terms"} and (args.delivery or args.peers):
        parser.error("Delivery filters apply to ledger, copy, history, arms and segments only")
    if args.field and args.view not in {"plan", "worked"}:
        parser.error("--field requires --view plan or --view worked")
    requests = {}
    for label, filename in (("scored", "marketing_requests.csv"), ("sample", "sample_marketing_requests.csv")):
        for request in rows(data / filename):
            key = request["case_id"]
            if key in requests:
                parser.error(f"Ambiguous request ID {key}")
            requests[key] = label, request
    missing = set(args.cases) - requests.keys()
    if missing:
        parser.error(f"Unknown request IDs {sorted(missing)}")

    if args.view in {"plan", "worked"}:
        plans = {}
        if args.view == "worked":
            for row in rows(data / "sample_output.csv"):
                plans[row["case_id"]] = {k: json.loads(v) if k.endswith("_json") else v for k, v in row.items()}
        else:
            for label in {requests[key][0] for key in args.cases}:
                path = args.runs / (label + ".json")
                if not path.is_file():
                    parser.error(f"Missing local {path.name}. Use source views or point --runs to a review run.")
                for record in json.loads(path.read_text(encoding="utf-8")):
                    plans[record["request"]["case_id"]] = record["plan"]
        for key in args.cases:
            if key not in plans:
                parser.error(f"No {args.view} answer for {key}")
            unknown = set(args.field) - plans[key].keys()
            if unknown:
                parser.error(f"Unknown columns {sorted(unknown)}")
            emit(key, {k: plans[key][k] for k in args.field} if args.field else plans[key])
        return

    if args.view == "request":
        for key in args.cases:
            label, request = requests[key]
            emit(label, request)
        return

    with closing(db_open(data)) as db:
        for key in args.cases:
            label, request = requests[key]
            print(f"## {key} ({label}), cutoff {request['as_of']}. Raw rows can include later reports.")
            evidence(db, request, args.view, args.peers, set(args.delivery))


if __name__ == "__main__":
    main()
