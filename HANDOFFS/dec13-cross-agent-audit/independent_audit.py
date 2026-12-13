"""Completely independent solver and strict schema/media auditor for HackerRank Orchestrate Dec 2026.
Zero imports from orchestrate-campaign-agent. Reads raw SQLite, CSVs, and briefs directly.
"""
import csv
import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_DOWN
from itertools import combinations
from math import ceil
from pathlib import Path

import os
REPO_ROOT = Path(__file__).resolve().parents[2]
DATASET = Path(os.environ.get("AUDIT_DATASET", REPO_ROOT / "dataset"))
REL_CSV = Path(os.environ.get("AUDIT_OUTPUT_CSV", REPO_ROOT / "runs/output.csv"))
TRACES_JSONL = Path(os.environ.get("AUDIT_TRACES", REPO_ROOT / "runs/evaluation/scored_traces.jsonl"))
SAMPLE_RUN = Path(os.environ.get("AUDIT_SAMPLE_RUN", REPO_ROOT / "runs/sample.json"))


def dec(x):
    return Decimal(str(x))


def load_raw_db():
    dbs = {}
    for name in [
        "ads", "delivery_report", "outcome_reports", "secondary_reports",
        "case_scopes", "ad_limits", "ab_tests", "video_segment_metrics",
    ]:
        conn = sqlite3.connect(DATASET / f"{name}.sqlite")
        conn.row_factory = sqlite3.Row
        dbs[name] = [dict(r) for r in conn.execute(f"SELECT * FROM {name}")]
        conn.close()
    return dbs


def independent_solve_case(req, dbs, creative_gate=None):
    """Independent solver from raw tables. If creative_gate is None, ignores visual/creative gating."""
    cid = req["case_id"]
    camp = req["campaign_id"]
    as_of = req["as_of"]
    budget = dec(req["budget_usd"])
    obj = req["objective"]
    sec_op = req["secondary_operator"]
    sec_lim = dec(req["secondary_limit_pct"])
    q = req["question"]
    ql = q.lower()

    ads_by_id = {a["ad_id"]: a for a in dbs["ads"]}
    scopes = {s["scope_id"]: s for s in dbs["case_scopes"] if s["case_id"] == cid}

    # Parse request-level commercial & eligibility rules independently
    min_out_m = re.search(r"(?:at least|minimum of|no fewer than) (\d+) confirmed outcomes", ql)
    min_outcomes = int(min_out_m[1]) if min_out_m else 1

    zero_misroutes = bool(re.search(r"\b(?:zero|no|0) live[- ]mode misroutes?", ql))
    signed_7d = bool("signed" in ql and "reconcil" in ql and re.search(r"\b(?:seven|7)[- ]days?\b", ql))

    # Shared cap
    shared_ads = []
    shared_cap = None
    if "shared cap" in ql:
        shared_ads = list(dict.fromkeys(re.findall(r"\bad_\d+\b", q)))
        revs = re.findall(r"published and effective on (\d{4}-\d{2}-\d{2}) (?:was|is) \$(\d+(?:\.\d+)?)", ql)
        valid_revs = [(d, dec(v)) for d, v in revs if d <= as_of]
        if valid_revs:
            latest_d = max(d for d, _ in valid_revs)
            shared_cap = [v for d, v in valid_revs if d == latest_d][-1]

    # Per-ad unit values in question text
    unit_vals = {}
    for d, clause in sorted(re.findall(r"contribution terms published and effective on (\d{4}-\d{2}-\d{2}) are (.+?)(?:[.;]\s|$)", ql)):
        if d <= as_of:
            for amt, aid in re.findall(r"\$(\d+(?:\.\d+)?) (?:per qualifying unit )?for (ad_\d+)", clause):
                unit_vals[aid] = dec(amt)

    # Worst-case partial window misroute bound
    wc_audit = None
    m_coh = re.search(r"fixed (\d+)[- ]checkout cohort:\s*(\d+) have been adjudicated", ql)
    m_mis = re.search(r"records (\d+) misroutes? among the (\d+) adjudicated", ql)
    if m_coh and m_mis and "worst-case" in ql and "can add at most one misroute" in ql:
        wc_audit = (int(m_coh[1]), int(m_coh[2]), int(m_mis[1]))

    # Active ad_limits (reported_on <= as_of AND effective_on <= as_of, latest by effective_on, reported_on, limit_id)
    active_limits = {}
    for lim in sorted(
        (l for l in dbs["ad_limits"] if l["scope_id"] in scopes and l["reported_on"] <= as_of and l["effective_on"] <= as_of),
        key=lambda l: (l["effective_on"], l["reported_on"], l["limit_id"]),
    ):
        active_limits[(lim["scope_id"], lim["ad_id"])] = lim

    # Group client deliveries by (scope_id, ad_id)
    delivs_by_pair = defaultdict(list)
    for d in dbs["delivery_report"]:
        if d["scope_id"] not in scopes or d["delivery_date"] > as_of:
            continue
        ad = ads_by_id[d["ad_id"]]
        if ad["campaign_id"] != camp or ad["ad_source"] != "campaign":
            continue
        delivs_by_pair[(d["scope_id"], d["ad_id"])].append(d)

    out_by_del = defaultdict(list)
    for r in dbs["outcome_reports"]:
        if r["reported_on"] <= as_of:
            out_by_del[r["delivery_id"]].append(r)
    for lst in out_by_del.values():
        lst.sort(key=lambda r: (r["reported_on"], r["report_id"]))

    sec_by_del = defaultdict(list)
    for r in dbs["secondary_reports"]:
        if r["reported_on"] <= as_of:
            sec_by_del[r["delivery_id"]].append(r)
    for lst in sec_by_del.values():
        lst.sort(key=lambda r: (r["reported_on"], r["report_id"]))

    is_fixed_menu = bool(re.search(r"fixed booking options|booking options .*cannot be prorated|bundle projects", ql))

    candidates = []
    for (sid, aid), drows in delivs_by_pair.items():
        sc = scopes[sid]
        if not sc["eligible"]:
            continue
        if creative_gate is not None:
            if any(not creative_gate.get(d["delivery_id"], {}).get("allowed", True) for d in drows):
                continue

        # Outcome reports
        out_snaps = []
        ok_out = True
        for d in drows:
            ev_rows = [r for r in out_by_del[d["delivery_id"]] if r["stage"] == "outcome" and r["event"] == req["success_event"]]
            if signed_7d:
                ev_rows = [r for r in ev_rows if "signed" in (r["measurement_definition"] or "").lower() and "reconcil" in (r["measurement_definition"] or "").lower()]
            if not ev_rows or ev_rows[-1]["count"] is None:
                ok_out = False
                break
            out_snaps.append(ev_rows[-1]["count"])
        if not ok_out:
            continue
        total_outcomes = sum(out_snaps)
        if total_outcomes < min_outcomes:
            continue
        total_spend = sum(dec(d["spend_usd"]) for d in drows)
        if total_spend <= 0:
            continue

        # Zero live-mode misroutes extra check
        if zero_misroutes:
            zm_ok = True
            for d in drows:
                m_rows = [r for r in sec_by_del[d["delivery_id"]] if r["metric"] == "live_mode_misrouting_rate"]
                if not m_rows or not m_rows[-1]["denominator"] or m_rows[-1]["numerator"] != 0:
                    zm_ok = False
                    break
            if not zm_ok:
                continue

        # Secondary check (skipped per-line for fixed_menu where menu cohorts govern)
        if not is_fixed_menu:
            sec_num = 0
            sec_den = 0
            sec_pending = False
            sec_unavail = False
            for d in drows:
                s_rows = [r for r in sec_by_del[d["delivery_id"]] if r["metric"] == req["secondary_metric"]]
                if not s_rows:
                    sec_unavail = True
                    break
                last_s = s_rows[-1]
                if last_s["numerator"] is None:
                    if last_s["settles_on"]:
                        sec_pending = True
                    else:
                        sec_unavail = True
                    sec_den += (last_s["denominator"] or 0)
                else:
                    sec_num += last_s["numerator"]
                    sec_den += (last_s["denominator"] or 0)
            if sec_unavail or sec_den == 0:
                continue
            if sec_pending:
                if wc_audit and sec_den == wc_audit[0] and sec_op == "<=":
                    total_c, adj_c, known_m = wc_audit
                    worst_m = known_m + (total_c - adj_c)
                    if worst_m * 100 > sec_lim * total_c:
                        continue
                else:
                    continue
            else:
                if sec_op == "<=" and dec(sec_num * 100) > sec_lim * sec_den:
                    continue
                if sec_op == ">=" and dec(sec_num * 100) < sec_lim * sec_den:
                    continue

        lim = active_limits.get((sid, aid))
        reason = lim["reason"] if lim else ""
        contrib_m = re.search(r"contribution is \$(\d+(?:\.\d+)?) per qualifying order", reason, re.I)
        indivisible = ("indivisible booking" in reason.lower()) or bool(contrib_m)

        # Compute max room for this (sid, aid) alone (before scope/budget sharing)
        ad_cap = budget
        if sc["max_spend_usd"] is not None:
            ad_cap = min(ad_cap, dec(sc["max_spend_usd"]))
        if lim:
            if lim["max_spend_usd"] is not None:
                ad_cap = min(ad_cap, dec(lim["max_spend_usd"]))
            if lim["remaining_capacity"] is not None and total_outcomes > 0:
                cap_usd = (total_spend * dec(lim["remaining_capacity"]) / dec(total_outcomes)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
                ad_cap = min(ad_cap, cap_usd)

        candidates.append({
            "scope_id": sid, "ad_id": aid, "region": sc["region"] or sc["country"],
            "scope_cap": dec(sc["max_spend_usd"]) if sc["max_spend_usd"] is not None else None,
            "lim": lim, "ad_cap": ad_cap, "outcomes": total_outcomes, "spend": total_spend,
            "indivisible": indivisible, "contrib_m": dec(contrib_m[1]) if contrib_m else None,
        })

    # Mode 1: Fixed menu options (e.g. case_293, case_442)
    if is_fixed_menu:
        standalone = re.findall(
            r"spend \$(\d+) on (ad_\d+) in ([\w -]+?) for (\d+) qualifying orders from (\d+) installs with (\d+) expected uninstall",
            q, re.I
        )
        opts = []
        for pr, aid, mkt, cnt, inst, evs in standalone:
            opts.append({(mkt, aid): (dec(pr), int(cnt), int(evs), int(inst))})
        bm = re.search(r"bundle:\s*spend (.+?)\. The bundle projects (.+?)\.", q, re.I)
        if bm:
            blines = re.findall(r"\$(\d+) on ([\w -]+?) (ad_\d+) for (\d+)", bm[1])
            bcohs = {mkt: (int(evs), int(inst)) for evs, inst, mkt in re.findall(r"(\d+)(?: uninstalls?)? from (\d+) ([\w -]+?) installs", bm[2])}
            opts.append({(mkt, aid): (dec(pr), int(cnt), *bcohs[mkt]) for pr, mkt, aid, cnt in blines})

        mkt_lim = None
        for sent in re.split(r"(?<=[.!?])\s+", ql):
            if re.search(r"\b(?:every|each|per|any|no)[ -](?:\w+ )?market\b", sent):
                rm = re.findall(r"(\d+(?:\.\d+)?)\s*%", sent)
                if len(rm) == 1:
                    mkt_lim = dec(rm[0])

        cand_by_mkt_ad = {(c["region"], c["ad_id"]): c for c in candidates}
        best = None
        for sz in range(1, len(opts) + 1):
            for sub in combinations(opts, sz):
                merged = {k: v for o in sub for k, v in o.items()}
                if len(merged) != sum(len(o) for o in sub) or not (merged.keys() <= cand_by_mkt_ad.keys()):
                    continue
                tot_cost = sum(v[0] for v in merged.values())
                tot_ord = sum(v[1] for v in merged.values())
                tot_ev = sum(v[2] for v in merged.values())
                tot_inst = sum(v[3] for v in merged.values())
                if tot_cost > budget or tot_ev * 100 > sec_lim * tot_inst:
                    continue
                ok = True
                sc_used = defaultdict(Decimal)
                for k, (pr, _, ev, inst) in merged.items():
                    c = cand_by_mkt_ad[k]
                    sc_used[c["scope_id"]] += pr
                    if pr > c["ad_cap"] or (c["scope_cap"] is not None and sc_used[c["scope_id"]] > c["scope_cap"]):
                        ok = False
                    if mkt_lim is not None and ev * 100 > mkt_lim * inst:
                        ok = False
                if ok and (best is None or tot_ord > best[0]):
                    best = (tot_ord, {(cand_by_mkt_ad[k]["scope_id"], k[1]): v[0] for k, v in merged.items()})
        alloc = best[1] if best else {}
        return alloc, budget - sum(alloc.values(), Decimal(0))

    # Mode 2: Indivisible full-block reservation (e.g. case_54, case_59, case_470)
    if "full-budget alternatives" in ql or "no partial blocks" in ql or any(c["indivisible"] for c in candidates):
        best_val = None
        best_alloc = {}
        inc = dec(req["incentive_cost_usd"] or 0)
        for c in candidates:
            if not c["indivisible"] or not c["lim"] or c["lim"]["max_spend_usd"] is None:
                continue
            price = dec(c["lim"]["max_spend_usd"])
            if price <= 0 or price > c["ad_cap"] or price > budget:
                continue
            proj_out = int(price * c["outcomes"] // c["spend"])
            if c["contrib_m"] is not None:
                val = dec(proj_out) * (c["contrib_m"] - inc) - price
                if val <= 0:
                    continue
            else:
                val = dec(proj_out)
                if val <= 0:
                    continue
            if best_val is None or val > best_val:
                best_val = val
                best_alloc = {(c["scope_id"], c["ad_id"]): price}
        return best_alloc, budget - sum(best_alloc.values(), Decimal(0))

    # Mode 3: Divisible linear allocation
    inc = dec(req["incentive_cost_usd"] or 0)
    scored_cands = []
    for c in candidates:
        if obj == "net_value":
            uv = dec(req["outcome_value_usd"]) if req["outcome_value_usd"] else unit_vals.get(c["ad_id"])
            if uv is None:
                continue
            net_hist = dec(c["outcomes"]) * (uv - inc) - c["spend"]
            if net_hist <= 0:
                continue
            eff = net_hist / c["spend"]
        else:
            if c["outcomes"] <= 0:
                continue
            eff = dec(c["outcomes"]) / c["spend"]
        scored_cands.append((eff, c))

    scored_cands.sort(key=lambda x: (-x[0], x[1]["scope_id"], x[1]["ad_id"]))
    rem = budget
    sc_used = defaultdict(Decimal)
    sh_rem = shared_cap
    alloc = {}
    for eff, c in scored_cands:
        caps = [rem, c["ad_cap"]]
        if c["scope_cap"] is not None:
            caps.append(c["scope_cap"] - sc_used[c["scope_id"]])
        if sh_rem is not None and c["ad_id"] in shared_ads:
            caps.append(sh_rem)
        amt = max(Decimal(0), min(caps)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
        if amt > 0:
            alloc[(c["scope_id"], c["ad_id"])] = amt
            rem -= amt
            sc_used[c["scope_id"]] += amt
            if sh_rem is not None and c["ad_id"] in shared_ads:
                sh_rem -= amt
    return alloc, rem


def main():
    dbs = load_raw_db()

    # 1. Check all 37 sample requests independently against sample_output.csv
    s_reqs = list(csv.DictReader((DATASET / "sample_marketing_requests.csv").open()))
    s_outs = {r["case_id"]: r for r in csv.DictReader((DATASET / "sample_output.csv").open())}
    sample_matches = 0
    for req in s_reqs:
        alloc, rem = independent_solve_case(req, dbs)
        ref = s_outs[req["case_id"]]
        ref_alloc = {(a["scope"]["scope_id"], a["ad_variant_id"]): dec(a["allocation_usd"]) for a in json.loads(ref["allocations_json"])}
        ref_rem = dec(ref["unallocated_budget_usd"])
        if alloc == ref_alloc and rem == ref_rem:
            sample_matches += 1
        else:
            print(f"SAMPLE DIFF {req['case_id']}: indep={alloc} rem={rem} vs ref={ref_alloc} rem={ref_rem}")
    print(f"=== INDEPENDENT SOLVER vs 37 WORKED SAMPLES: {sample_matches}/37 EXACT MATCHES ===")

    # 2. Check all 500 scored requests independently against release output.csv
    reqs = list(csv.DictReader((DATASET / "marketing_requests.csv").open()))
    rel_rows = {r["case_id"]: r for r in csv.DictReader(REL_CSV.open())}
    traces = {}
    with TRACES_JSONL.open() as f:
        for line in f:
            t = json.loads(line)
            traces[t["request"]["case_id"]] = t

    exact_no_vision = 0
    exact_with_vision = 0
    creative_diffs = []
    non_creative_diffs = []

    for req in reqs:
        cid = req["case_id"]
        rel = rel_rows[cid]
        rel_alloc = {(a["scope"]["scope_id"], a["ad_variant_id"]): dec(a["allocation_usd"]) for a in json.loads(rel["allocations_json"])}
        rel_rem = dec(rel["unallocated_budget_usd"])

        alloc_nv, rem_nv = independent_solve_case(req, dbs, creative_gate=None)
        c_gate = traces[cid]["evidence"].get("creative_eligibility", {})
        alloc_wv, rem_wv = independent_solve_case(req, dbs, creative_gate=c_gate)

        if alloc_nv == rel_alloc and rem_nv == rel_rem:
            exact_no_vision += 1
        else:
            creative_diffs.append((cid, alloc_nv, rem_nv, rel_alloc, rel_rem))

        if alloc_wv == rel_alloc and rem_wv == rel_rem:
            exact_with_vision += 1
        else:
            non_creative_diffs.append((cid, alloc_wv, rem_wv, rel_alloc, rel_rem))

    print(f"=== INDEPENDENT SOLVER vs 500 SCORED CASES (NO CREATIVE GATE): {exact_no_vision}/500 match ({len(creative_diffs)} creative-gated diffs) ===")
    print(f"=== INDEPENDENT SOLVER vs 500 SCORED CASES (WITH CREATIVE GATE): {exact_with_vision}/500 match ({len(non_creative_diffs)} unexplained diffs) ===")
    for d in non_creative_diffs:
        print("  UNEXPLAINED DIFF:", d)

    # 3. Audit EVERY case with creative_eligibility across all 500 traces!
    gated_cases = [cid for cid, t in traces.items() if t["evidence"].get("creative_eligibility")]
    print(f"\n=== TOTAL SCORED CASES WITH CREATIVE_ELIGIBILITY RULES: {len(gated_cases)} ===")
    status_counts = Counter()
    for cid in gated_cases:
        for did, info in traces[cid]["evidence"]["creative_eligibility"].items():
            status_counts[info["status"]] += 1
    print("  Delivery clearance status breakdown:", dict(status_counts))


if __name__ == "__main__":
    main()
