"""Reconstruct completed experiments from assigned deliveries and their observed payloads."""

from collections import defaultdict
from math import exp, sqrt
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
    distinct = re.search(r"\b(disjoint|mutually exclusive|passed deduplication|distinct eligible keys)\b", evidence)
    assigned_batches = "randomized share" in evidence and "assigned treatment has multiple deliveries" in evidence
    if len(rows) == 1 or ((distinct or assigned_batches) and not (split or overlap)):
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


def precision_note(a, b):
    """Descriptive log-rate ratio under independent Poisson counts and fixed spend."""
    if any((s["outcomes"] or 0) < 10 or s["spend_usd"] <= 0 or
           s["primary"]["status"] != "confirmed" for s in (a, b)):
        return ""
    ratio = (b["outcomes"] / b["spend_usd"]) / (a["outcomes"] / a["spend_usd"])
    factor = exp(1.96 * sqrt(1 / a["outcomes"] + 1 / b["outcomes"]))
    lo, hi = ratio / factor, ratio * factor
    caveat = " Equal efficiency remains plausible." if lo <= 1 <= hi else ""
    return (f"Outcomes per dollar, {b['arm_id']} vs {a['arm_id']}, ratio {ratio:.2f} "
            f"(approximate 95% interval {lo:.2f}–{hi:.2f} under independent Poisson counts).{caveat}")


def translation(rows, design=""):
    """Use script evidence and the experiment description separately from audience language."""
    def label(row):
        copy = row["ad_copy"] or ""
        if re.search(r"[\u0c00-\u0c7f]", copy):
            return "Telugu"
        if re.search(r"[\u0900-\u097f]", copy):
            documented = re.search(r"\blanguage from \w+ to (Marathi|Hindi|Nepali)\b", design, re.I)
            return documented[1].title() if documented else "Devanagari script"
        return "English" if re.search(r"[a-zA-Z]", copy) else None

    captions = list(dict.fromkeys(map(label, rows)))
    if len(captions) == 2 and None not in captions:
        return " to ".join(captions)
    return None


def assigned_translation(rows, records):
    """Bind each arm's language declaration to the caption actually delivered."""
    declarations = set()
    captions = {}
    for row, record in zip(rows, records):
        description = record["changed_element"]
        directions = re.findall(r"\bad copy language from (\w+) to (\w+)\b", description, re.I)
        if not directions:
            continue
        opening = re.search(r'caption opens with [“"]([^”"]+)[”"]', description, re.I)
        quote = opening[1].removesuffix("…") if opening else ""
        copy = row["ad_copy"] or ""
        if not quote or not copy.startswith(quote):
            return None
        declarations.update((a.title(), b.title()) for a, b in directions)
        captions.setdefault(record["arm_id"], set()).add(copy)
    if not declarations:
        return translation(rows)
    if len(declarations) != 1 or len(captions) != 2 or any(len(c) != 1 for c in captions.values()):
        return None
    if len({r["ad_copy"] for r in rows}) != 2:
        return None
    original, translated = declarations.pop()
    if original == translated:
        return None
    return f"{original} to {translated}"


def describe_changes(rows, design, records=()):
    """Detect bundle changes the recorded experiment title can obscure."""
    varied, fixed = [], []
    language = assigned_translation(rows, records) if records else translation(rows, design)
    for key, label in [("ad_copy", "copy"), ("cta", "CTA"), ("media_path", "creative asset"),
                       ("language", "audience language"), ("audience", "audience"),
                       ("region", "market"), ("platform", "platform"), ("channel", "placement")]:
        values = list(dict.fromkeys(row[key] or "none" for row in rows))
        if len(values) > 1:
            if key == "ad_copy" and language:
                label = f"caption language ({language})"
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
    for key, label in (("country", "country"), ("age_band", "age band"), ("device", "device"), ("os", "OS")):
        if len({row[key] for row in rows}) > 1:
            varied.append(label)
    windows = []
    for row in rows:
        if row["segments"]:
            start = min(s["segment_start_ms"] for s in row["segments"]) / 1000
            end = max(s["segment_end_ms"] for s in row["segments"]) / 1000
            windows.append((start, end))
    if len(set(windows)) > 1:
        varied.append("served playback window")
    components = re.search(r"changed in both ([^.]+?) and ([^.]+)\.", design)
    if components and "creative asset" in varied:
        varied = [v for v in varied if v != "creative asset"]
        varied.extend(components.groups())
    if "different advertised" in design or "destination changed" in design:
        varied.append("edition and destination")
    if not varied:
        varied.append("recorded treatment as delivered")
    return varied, fixed


def render_finding(request, records, deliveries, varied, stats):
    """Format a comparison from measured arms and the original assignment records."""
    by_id = {d["delivery_id"]: d for d in deliveries}
    notes = []
    for stat in stats:
        arm = stat["arm_id"]
        ad = by_id[stat["delivery_ids"][0]]["ad_id"]
        if "strata" in stat:
            detail = ". ".join(f"{s['delivery_ids'][0]} recorded {summarize_metric(s)}" for s in stat["strata"])
            notes.append(f"{arm} has separate cohorts. {detail}.")
        else:
            ids = ", ".join(stat["delivery_ids"])
            notes.append(f"{arm} ({ad}, {ids}) recorded {summarize_metric(stat)}.")
    broken = any("strata" in arm for arm in stats)
    assignment = records[0]["assignment_method"]
    if broken:
        notes.append(f"{assignment} Keep the batches separate. The opening line cannot be credited with a lift across these cohorts. Rerun on one deduplicated, randomized roster.")
        support = "separate cohorts"
    elif any(s["primary"]["value"] is None or s["secondary"]["meets_limit"] is None for s in stats):
        notes.append("Wait for the cohort reports before declaring a winner.")
        support = "incomplete"
    else:
        randomized = all(
            re.search(r"\b(?:at random|randomized|randomization)\b", r["assignment_method"], re.I)
            and not re.search(r"\b(?:not|never|non)[ -]random", r["assignment_method"], re.I)
            for r in records
        )
        if any(s["pooled"] for s in stats):
            notes.append(f"Combined disjoint deliveries by adding dollars and counts. {assignment}")
        if not randomized:
            notes.append("The records do not establish random assignment. Treat this comparison as descriptive.")
        support = "whole ad" if len(varied) > 1 else "single change"
        language = assigned_translation(deliveries, records)
        if len(varied) > 1:
            notes.append("Compare the complete variants. Several attributes moved together, so individual effects remain unknown.")
        elif not language:
            notes.append(f"The observed difference concerns {varied[0]} within this audience.")
        if language:
            settings = ", ".join(dict.fromkeys(d["language"] or "unreported" for d in deliveries))
            notes.append(f"The caption changed from {language} with audience setting {settings}.")
            if not translation(deliveries):
                # A shared writing system cannot show the difference by itself.
                openings = [re.split(r"(?<=[.!?])\s+|\n", copy.strip(), maxsplit=1)[0]
                            for copy in dict.fromkeys(d["ad_copy"] for d in deliveries)]
                notes.append(f"The two openings were “{openings[0]}” and “{openings[1]}”.")
            if len(varied) == 1 and randomized:
                notes.append(f"The comparison isolates this translation with the same "
                             f"“{deliveries[0]['cta']}” button and original artwork in the tested cohort.")
                if "store address" in request["question"].lower():
                    notes.append("The historical test measured the full storefront image. A crop remains untested.")
            elif len(varied) > 1:
                buttons = list(dict.fromkeys(d["cta"] or "no button" for d in deliveries))
                if len(buttons) > 1:
                    notes.append(f"The combined result includes the button change from {' to '.join(buttons)}.")
                notes.append("Translation alone cannot be credited for that difference.")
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
        if note := precision_note(a, b):
            notes.append(note)
    return support, " ".join(notes)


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
        varied, fixed = describe_changes(deliveries, " ".join(r["changed_element"].lower() for r in records), records)
        fixed.extend(dict.fromkeys(short(r["held_fixed"].split(". ")[0], 200) for r in records))
        stats = []
        for arm, assigned in arms.items():
            rows = [lookup[r["delivery_id"]] for r in assigned]
            audit = " ".join(f"{item['assignment_method']} {item['held_fixed']}" for item in assigned)
            stat = audit_arm(arm, rows, audit, request, measure)
            stats.append(stat)
        support, finding = render_finding(request, records, deliveries, varied, stats)
        results.append({
            "comparison_id": test, "status": "analyzed", "arms": list(arms),
            "varied": varied, "held_fixed": fixed, "arm_results": stats,
            "support": support, "finding": finding,
        })
    return results


def cite(plan, source, detail, **attributes):
    refs = plan["evidence_refs_json"]
    if source and not any(ref["source_id"] == source and ref["detail"] == detail for ref in refs):
        refs.append({"source_id": source, "detail": detail, **attributes})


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
        d[k] == peer[k] for k in (
            "country", "region", "audience", "platform", "channel", "language", "age_band", "device", "os"
        )
    )]
    def engagement(row):
        return next((report for report in reversed(row["funnel"])
                     if report["event"] in {"outbound_click", "engagement_interaction"}), None)

    signal = engagement(peer)
    reason = f"{peer['delivery_id']} covers {peer['brand']} in {peer['region'] or peer['country']}."
    if cited and peer["delivery_id"] not in cited:
        reason = (f"{', '.join(sorted(cited))} belongs to the client. "
                  f"Treat the named peer separately. {reason}")
    benchmark_use = "idea"
    if signal and peer["impressions"] and signal["count"] is not None:
        unit = signal["event"].replace("_", " ")
        rate = 100 * signal["count"] / peer["impressions"]
        label = signal["measurement_definition"] or ""
        reason += (f" The {unit} rate was {signal['count']}/{peer['impressions']} "
                   f"({rate:.2f}%). {label}")
        cite(plan, signal["report_id"], reason)
        for client in matched:
            report = engagement(client)
            if (report and report["event"] == signal["event"] and report["count"] is not None
                    and client["impressions"] and label and report["measurement_definition"] == label
                    and not re.search(r"\b(?:partial|incomplete)\b", label, re.I)):
                benchmark_use = "descriptive"
                client_rate = 100 * report["count"] / client["impressions"]
                reason += (f" Compare this descriptively with {client['delivery_id']} at "
                           f"{report['count']}/{client['impressions']} ({client_rate:.2f}%) "
                           "over the same window. Set goals from client results.")
                cite(plan, report["report_id"], f"Same engagement definition and dates. {label}")
                break
        if benchmark_use == "idea" and matched:
            reason += " The event or window differs from the client extract. Avoid using this rate as a target."
    if outcome:
        reason += f" Its outcome was {outcome['event'].replace('_', ' ')}."
        cite(plan, outcome["report_id"], outcome["measurement_definition"] or outcome["event"])
    if same_event:
        reason += " Matching event labels across brands do not establish equivalent customers or acquisition costs."
    else:
        reason += " Different qualifying events rule out transferring the acquisition cost."
    if not matched:
        reason += " Audience or placement differs. Borrow only the creative idea. Avoid setting a peer-based target."
    cite(plan, peer["delivery_id"], reason, benchmark_use=benchmark_use)
    if reference:
        cite(plan, observation["source_id"] if observation else peer["ad_id"], reference)
    plan["rationale"] += " " + reason
    return {"brand": peer["brand"], "reference": reference, "ad_copy": short(peer["ad_copy"], 120)}
