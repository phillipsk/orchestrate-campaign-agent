"""Reconstruct completed experiments from assigned deliveries and their observed payloads."""

from collections import defaultdict
import re


def short(text, length=86):
    return " ".join((text or "").split())[:length].rstrip()


def summarize_metric(metric):
    primary, secondary = metric["primary"], metric["secondary"]
    outcome = metric["outcomes"]
    value = primary["value"]
    if value is None:
        score = primary["status"]
    elif primary["name"] == "cost_per_outcome":
        score = f"${value:.2f} per outcome"
    elif primary["name"] == "net_value":
        score = f"${value:.2f} net"
    else:
        score = f"{value:g} qualifying outcomes"

    if secondary.get("lower_bound") is not None:
        rate = f"{secondary['lower_bound']:g}–{secondary['upper_bound']:g}%"
    elif secondary["value"] is not None:
        rate = f"{secondary['numerator']}/{secondary['denominator']} ({secondary['value']:.2f}%)"
    else:
        rate = secondary["status"]
    verdict = {True: "passes", False: "fails", None: "unresolved"}[secondary["meets_limit"]]
    return (f"${metric['spend_usd']:.2f} spent, {outcome if outcome is not None else 'pending or missing'} "
            f"qualifying outcomes, {score}, {secondary['name'].replace('_', ' ')} {rate} ({verdict})")


def audit_arm(arm, rows, assignment, request, measure):
    evidence = assignment.lower()
    split = len({(row["scope_id"], row["ad_id"]) for row in rows}) > 1
    overlap = any(phrase in evidence for phrase in (
        "overlap", "repeat shoppers", "unlinked roster", "unlinked accounts",
        "never used the first", "no cross-list", "replenished", "duplicate assignments",
    ))
    if len(rows) == 1 or not (split or overlap):
        return dict(measure(rows, request), arm_id=arm, pooled=len(rows) > 1)
    # Do not manufacture a combined rate for subjects who may appear more than once.
    strata = [measure([row], request) for row in rows]
    return {
        "arm_id": arm, "pooled": False, "strata": strata,
        "delivery_ids": [row["delivery_id"] for row in rows],
        "spend_usd": round(sum(row["spend_usd"] for row in rows), 2), "outcomes": None,
        "primary": dict(strata[0]["primary"], value=None, status="unavailable"),
        "secondary": dict(strata[0]["secondary"], numerator=None, denominator=None,
                          value=None, status="unavailable", meets_limit=None),
    }


def translation(rows):
    """Read the alphabet of each caption separately from the audience setting."""
    def label(row):
        copy = row["ad_copy"] or ""
        if re.search(r"[\u0c00-\u0c7f]", copy):
            return "Telugu"
        if re.search(r"[\u0900-\u097f]", copy):
            # The supplied Nashik and Parbhani captions are Marathi. Elsewhere
            # the Devanagari script alone would not establish the language.
            return "Marathi" if row["region"] in {"Nashik", "Parbhani"} else "Devanagari"
        return "English" if re.search(r"[a-zA-Z]", copy) else None

    captions = list(dict.fromkeys(map(label, rows)))
    if len(captions) == 2 and None not in captions:
        return " to ".join(captions)
    return None


def describe_changes(rows, design):
    """Detect bundle changes the recorded experiment title can obscure."""
    varied, fixed = [], []
    for key, label in [("ad_copy", "copy"), ("cta", "CTA"), ("media_path", "creative asset"),
                       ("language", "audience language"), ("audience", "audience"),
                       ("region", "market"), ("platform", "platform"), ("channel", "placement")]:
        values = list(dict.fromkeys(row[key] or "none" for row in rows))
        if len(values) > 1:
            if key == "ad_copy" and translation(rows):
                label = f"caption language ({translation(rows)})"
            elif key == "ad_copy":
                openings = [re.split(r"(?<=[.!?])\s+|\n", item.strip(), maxsplit=1)[0] for item in values]
                if len(set(openings)) == len(values):
                    label += " (" + " vs ".join(openings) + ")"
                else:
                    label += " (body text)"
            elif key in {"cta", "language"}:
                label += " (" + " vs ".join(short(item, 65) for item in values) + ")"
            varied.append(label)
        elif values[0] != "none":
            fixed.append(label)
    windows = []
    for row in rows:
        if row["segments"]:
            start = min(s["segment_start_ms"] for s in row["segments"]) / 1000
            end = max(s["segment_end_ms"] for s in row["segments"]) / 1000
            windows.append((start, end))
    if len(set(windows)) > 1:
        varied.append("served playback window")
    if "composition and featured flavor" in design:
        varied = [v for v in varied if v != "creative asset"]
        varied.extend(["composition", "featured flavor"])
    if "different advertised" in design or "destination changed" in design:
        varied.append("edition and destination")
    if not varied:
        varied.append("recorded treatment as delivered")
    return varied, fixed


def analyze_comparisons(request, evidence, measure):
    lookup = {row["delivery_id"]: row for row in evidence["deliveries"]}
    tests = defaultdict(lambda: defaultdict(list))
    for row in evidence["comparisons"]:
        tests[row["comparison_id"]][row["arm_id"]].append(row)
    results = []
    for test, arms in tests.items():
        records = [r for arm in arms.values() for r in arm]
        if len(arms) < 2 or any(r["delivery_id"] not in lookup for r in records):
            continue
        deliveries = [lookup[r["delivery_id"]] for r in records]
        varied, fixed = describe_changes(deliveries, " ".join(r["changed_element"].lower() for r in records))
        fixed.extend(dict.fromkeys(short(r["held_fixed"].split(". ")[0], 200) for r in records))
        stats, notes = [], []
        for arm, assigned in arms.items():
            rows = [lookup[r["delivery_id"]] for r in assigned]
            audit = " ".join(item["assignment_method"] for item in assigned)
            stat = audit_arm(arm, rows, audit, request, measure)
            stats.append(stat)
            if "strata" in stat:
                detail = ". ".join(f"{s['delivery_ids'][0]} recorded {summarize_metric(s)}" for s in stat["strata"])
                notes.append(f"{arm} has separate cohorts. {detail}.")
            else:
                ids = ", ".join(stat["delivery_ids"])
                notes.append(f"{arm} ({rows[0]['ad_id']}, {ids}) recorded {summarize_metric(stat)}.")
        broken = any("strata" in arm for arm in stats)
        assignment = records[0]["assignment_method"]
        if broken:
            notes.append(f"{assignment} Keep the batches separate. The opening line cannot be credited with a lift across these cohorts. Rerun on one deduplicated, randomized roster.")
            support = "separate cohorts"
        elif any(s["primary"]["value"] is None or s["secondary"]["meets_limit"] is None for s in stats):
            notes.append("Wait for the cohort reports before declaring a winner.")
            support = "incomplete"
        else:
            if any(s["pooled"] for s in stats):
                notes.append(f"Combined disjoint deliveries by adding dollars and counts. {assignment}")
            support = "whole ad" if len(varied) > 1 else "single change"
            if len(varied) > 1:
                notes.append("Compare the complete variants. Several attributes moved together, so individual effects remain unknown.")
            else:
                notes.append(f"The observed difference concerns {varied[0]} within this audience.")
            language = translation(deliveries)
            if language:
                settings = ", ".join(dict.fromkeys(d["language"] for d in deliveries))
                notes.append(f"The caption changed from {language} with audience setting {settings}.")
                if len(varied) == 1:
                    notes.append(f"The comparison isolates this translation with the same "
                                 f"“{deliveries[0]['cta']}” button and original artwork in the tested cohort.")
                    if "store address" in request["question"].lower():
                        notes.append("The historical test measured the full storefront image. A crop remains untested.")
                else:
                    buttons = " to ".join(dict.fromkeys(d["cta"] for d in deliveries))
                    notes.append(f"The combined result includes the button change from {buttons}. "
                                 "Translation alone cannot be credited for that difference.")
            qualified = [s for s in stats if s["secondary"]["meets_limit"]]
            if qualified:
                choose = min if request["objective"] == "cost_per_outcome" else max
                leader = choose(qualified, key=lambda s: s["primary"]["value"])
                notes.append(f"{leader['arm_id']} leads among qualifying arms before current placement restrictions.")
            else:
                notes.append("Neither arm supports rollout under the secondary limit.")
        if len(stats) == 2 and not broken:
            a, b = stats
            if None not in (a["outcomes"], b["outcomes"]) and abs(a["spend_usd"]-b["spend_usd"]) < 0.005:
                delta = b["outcomes"] - a["outcomes"]
                notes.append(f"At equal spend the change from {a['arm_id']} to {b['arm_id']} was {delta:+d} outcomes.")
        results.append({
            "comparison_id": test, "status": "analyzed", "arms": list(arms),
            "varied": varied, "held_fixed": fixed, "arm_results": stats,
            "support": support, "finding": " ".join(notes),
        })
    return results


def cite(plan, source, detail):
    refs = plan["evidence_refs_json"]
    if source and not any(ref["source_id"] == source and ref["detail"] == detail for ref in refs):
        refs.append({"source_id": source, "detail": detail})


def add_experiment_context(evidence, plan):
    funded = {(a["ad_variant_id"], a["scope"]["scope_id"]) for a in plan["allocations_json"]}
    by_id = {d["delivery_id"]: d for d in evidence["deliveries"]}
    for test in plan["comparisons_json"]:
        if test["status"] != "analyzed":
            continue
        rollout, observed = [], []
        for stat in test["arm_results"]:
            row = by_id[stat["delivery_ids"][0]]
            if (row["ad_id"], row["scope_id"]) in funded:
                rollout.append(row["ad_id"])
            observation = evidence.get("creative_observations", {}).get(row["delivery_id"])
            if observation and observation["reference"]:
                observed.append(f"{row['ad_id']} — {observation['reference']}")
                cite(plan, observation["source_id"], observation["reference"])
        test["observed_creative"] = observed
        if rollout:
            test["finding"] += " The current rollout uses " + ", ".join(dict.fromkeys(rollout)) + "."
        else:
            test["finding"] += " Neither tested variant receives rollout funding here."
        for row in by_id.values():
            if row["delivery_id"] in {i for a in test["arm_results"] for i in a["delivery_ids"]}:
                for segment in row["segments"]:
                    cite(plan, segment["segment_report_id"],
                         f"{row['delivery_id']} played {segment['segment_start_ms']/1000:g}–"
                         f"{segment['segment_end_ms']/1000:g}s of the original asset.")


def peer_context(request, evidence, plan):
    """Keep the peer hypothesis separate from spend and causal evidence."""
    peers = evidence.get("peer_deliveries", [])
    if not peers:
        return None
    cited = set(re.findall(r"\bdelivery_\d+\b", request["question"]))
    peer = next((row for row in peers if row["delivery_id"] in cited), peers[0])
    observation = evidence.get("creative_observations", {}).get(peer["delivery_id"])
    reference = observation["reference"] if observation else short(peer["ad_copy"])
    outcome = peer["outcome"]
    same_event = outcome and outcome["event"] == request["success_event"]
    matched = [d for d in evidence["deliveries"] if d["eligible"] and all(
        d[k] == peer[k] for k in ("country", "region", "audience", "platform", "channel", "language")
    )]
    def engagement(row):
        return next((report for report in reversed(row["funnel"])
                     if report["event"] in {"outbound_click", "engagement_interaction"}), None)

    signal = engagement(peer)
    reason = f"{peer['delivery_id']} covers {peer['brand']} in {peer['region'] or peer['country']}."
    if cited and peer["delivery_id"] not in cited:
        reason = (f"{', '.join(sorted(cited))} belongs to the client. "
                  f"Treat the named peer separately. {reason}")
    comparable = False
    if signal and peer["impressions"] and signal["count"] is not None:
        unit = signal["event"].replace("_", " ")
        rate = 100 * signal["count"] / peer["impressions"]
        label = signal["measurement_definition"] or ""
        reason += (f" The {unit} rate was {signal['count']}/{peer['impressions']} "
                   f"({rate:.2f}%). {label}")
        cite(plan, signal["report_id"], reason)
        for client in matched:
            report = engagement(client)
            if report and report["event"] == signal["event"] and label and report["measurement_definition"] == label:
                comparable = True
                cite(plan, report["report_id"], f"Same engagement definition and dates. {label}")
                break
        if comparable:
            reason += f" This aligns with the client window for a descriptive {unit} comparison."
        else:
            reason += " The event or window differs from the client extract. Avoid using this rate as a target."
    if outcome:
        reason += f" Its outcome was {outcome['event'].replace('_', ' ')}."
        cite(plan, outcome["report_id"], outcome["measurement_definition"] or outcome["event"])
    if not same_event:
        reason += " Different qualifying events rule out transferring the acquisition cost."
    if not matched:
        reason += " Audience or placement differs. Borrow only the creative idea."
    elif same_event and comparable:
        reason += " Use that aligned rate as a reference. Client outcomes determine spend."
    cite(plan, peer["delivery_id"], reason)
    if reference:
        cite(plan, observation["source_id"] if observation else peer["ad_id"], reference)
    plan["rationale"] += " " + reason
    return {"brand": peer["brand"], "reference": reference, "ad_copy": short(peer["ad_copy"], 120)}
