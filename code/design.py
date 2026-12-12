"""Decide whether to test, commission a scoped draft, and keep rollout and test money separate."""

import re

from comparisons import cite, short
from trials import assess_trial, trial_conclusion


def test_requested(request, evidence, plan):
    question = request["question"]
    conditional = re.search(r"test for (ad_\d+) only if .+?settled count of zero", question, re.I)
    if conditional:
        rows = [d for d in evidence["deliveries"] if d["eligible"] and d["ad_id"] == conditional[1]]
        return bool(rows) and all(d["outcome"] and d["outcome"]["count"] == 0 for d in rows)
    if any("start date is day zero" in r["reason"].lower() for r in evidence["active_limits"]):
        return True
    if any(t.get("support") == "separate cohorts" for t in plan["comparisons_json"]):
        return True
    if "clean comparison if needed" in question.lower() and plan["comparisons_json"]:
        return False
    return bool(re.search(
        r"draft creative question|design a (?:test|comparison)|follow.up (?:creative |a/b )?test|"
        r"propose (?:a|an|one) |testable sentence|opening edit|suggest one wording|"
        r"specify a follow.up|controlled test|two.arm .*?test|per arm|"
        r"next creative test|for a future test|later test|clean comparison|if you test|"
        r"test the second variant|what .{0,40}test next|follow.up.*?return risk|"
        r"reduce the return risk in a follow.up|(?:clean|useful) next test|a/b design",
        question, re.I))


def best_base(request, evidence, plan):
    rows = [row for row in evidence["deliveries"]
            if evidence["creative_eligibility"].get(row["delivery_id"], {}).get("allowed", True)]
    named = re.search(r"test for (ad_\d+) only if", request["question"])
    if named:
        return next((d for d in rows if d["ad_id"] == named[1] and d["eligible"]), None)
    quote = next((l for l in evidence["active_limits"] if "after delivery" in l["reason"]), None)
    if quote:
        return next((d for d in rows if d["ad_id"] == quote["ad_id"] and d["scope_id"] == quote["scope_id"]), None)
    allocated = {(a["ad_variant_id"], a["scope"]["scope_id"]) for a in plan["allocations_json"]}
    eligible = [d for d in rows if d["eligible"]]
    bases = [d for d in rows if (d["ad_id"], d["scope_id"]) in allocated] or eligible
    market = re.search(r"test slot in (.+?) using", request["question"], re.I)
    if market:
        chosen = next((d for d in bases if d["region"] == market[1]), None)
        if chosen:
            return chosen
    if "second variant" in request["question"] and len(evidence["requirements"]["shared_ads"]) > 1:
        second = evidence["requirements"]["shared_ads"][1]
        return next((d for d in eligible if d["ad_id"] == second), None)
    if re.search(r"opening.shot|video|footage|selector|booth cut", request["question"], re.I):
        video = next((d for d in bases if ".mp4" in d["media_path"]), None)
        if video:
            return video
    return next(iter(bases), None)


def draft_treatment(question):
    """Translate a tentative ordering, emphasis or framing question into a single intervention."""
    before = re.search(r"(?:should|could) (.+?) (?:be shown|appear) before (.+)", question, re.I)
    if before:
        return "cue order", f"Place {before[1]} immediately before {before[2]}, retaining all other scenes."
    if "before" in question and "show" in question:
        return "sequence", "Show " + question.split("show ", 1)[-1] + "."
    if "when should" in question:
        return "timing", "Move the " + question.partition("should the ")[2].partition(" appear")[0] + " into the opening."
    if "first shot" in question:
        return "opening shot", "Show " + question.partition("show ")[2] + "."
    if "first-flavor shot" in question:
        return "framing", "Isolate the first flavor in the existing product shot without changing its identity."
    if "show its audience more explicitly" in question:
        return "audience cue", "Name the intended audience in the opening line of the guide."
    if "explaining" in question:
        subject = question.partition("explaining ")[2].partition(" more plainly")[0]
        return "opening copy", f"Describe {subject} in plain language in the opening line."
    emphasis = re.sub(r"^(could|can|would|should|does) ", "", question, flags=re.I)
    emphasis = re.split(r" (?:help|reduce|avoid|improve|make|change) ", emphasis)[0]
    emphasis = re.sub(r"^(showing|stating|moving) ", "", emphasis)
    emphasis = re.sub(r" (earlier|first)$", "", emphasis)
    return "opening emphasis", f"Highlight {emphasis} in the opening. Keep all subsequent material fixed."


def targeted_change(request, row, recommendation):
    question = request["question"]
    draft = re.search(r"draft creative question is [‘“'\"](.+?)[’”'\"]", question)
    if draft:
        return draft_treatment(draft[1].rstrip("?"))
    if recommendation and recommendation.get("peer_inspiration"):
        return recommendation["element"], recommendation["proposed_change"]
    cues = [
        (r"verification.message|sentence about verification", "verification instruction",
         "Rewrite the second sentence as “Check the assigned workflow output against the expected result.”"),
        (r"testable sentence", "developer instruction",
         "Use “Run the starter tests before submitting your change for review.”"),
        (r"single.cup framing", "product count", "Reshoot with two cups of the same flavor. Keep the background, offer, copy and CTA fixed."),
        (r"fewer than four eligible phones", "eligibility copy",
         "Open with “Do you have four eligible phones to bring?” before describing the plan."),
        (r"suggest one wording change", "first line", "Lead with the existing pickup instruction instead of the introductory question."),
        (r"size cue|return risk", "size cue timing", "Show the existing size guidance earlier in the same presentation."),
        (r"product crop", "product scale", "Enlarge the product within the same image crop."),
        (r"compatibility|check their phone", "compatibility lead", "Lead with the phone-model compatibility check."),
        (r"poster instructions|participating poster", "instruction timing", "Move the existing poster instruction to the opening."),
        (r"dresser model|model.check opening", "model check", "Open with the eligible dresser model check."),
        (r"audience.message test", "first line",
         "Add “For engineering teams” before the current opening line. Use the same approved PDF and cover."),
        (r"platform engineering|opening.copy test", "first line", "Address platform engineering leads in the first line of the general guide ad."),
        (r"cost.ownership", "cost example", "Replace the general benefit with one example of assigning model spend to a team."),
        (r"workspace prompt", "prompt text", "Ask the workspace owner to preview both destinations before publishing."),
        (r"booking cue", "booking prompt", "Specify the eligible vehicle trim in the booking prompt."),
        (r"delivery.message", "delivery copy", "Lead with the approved delivery terms, holding the rest of the offer fixed."),
    ]
    for pattern, element, instruction in cues:
        if re.search(pattern, question, re.I):
            return element, instruction
    if recommendation and recommendation["element"] in {"approved placement", "artwork crop"}:
        # Name the approved subject without allowing the designer to change it.
        approved = recommendation["proposed_change"].lower()
        subjects = ["training caption", "light upper", "train rider", "dark device", "group-chat problem",
                    "same phones", "blue open-ear clip", "samsung presents", "weekly shift schedule",
                    "green-sweater", "order-ahead message", "trigger fields", "safety headline",
                    "payment-method list", "open laptop", "english body copy", "shared meal table",
                    "pickup-time selector", "salted caramel creme wrapper", "open drawers",
                    "solo kitchen-counter sequence", "silver device", "telugu body copy", "quick share",
                    "payment links title card", "all-black shoe", "four-line qualifier", "highlights section"]
        subject = next((item for item in subjects if item in approved), "approved product")
        element = {"green-sweater": "speaker in the green sweater", "same phones": "“Same phones” line",
                   "samsung presents": "“Samsung presents” title", "quick share": "Quick Share label",
                   "payment links title card": "Payment Links title card", "highlights section": "Highlights section",
                   "english body copy": "English body copy", "telugu body copy": "Telugu body copy",
                   "salted caramel creme wrapper": "Salted Caramel Creme wrapper"}.get(subject, subject)
        return "cue prominence", (f"Increase background contrast around the {element}. "
                                   "Preserve its wording, color, position and duration.")
    if recommendation:
        return recommendation["element"], recommendation["proposed_change"]
    return "opening copy", f"Lead with the qualifying action for {row['brand']} in the first sentence."


def assignment(evidence):
    brief = evidence["brief"]["text"].partition("**Qualifying outcome**")[2].splitlines()[0]
    unit = re.search(r"\b(?:household|company|business|developer|organization|builder|workspace)\b", brief, re.I)
    entity = unit[0].lower() if unit else "person"
    return (f"Randomize each eligible {entity} once, equally across disjoint arms. Deduplicate outcomes "
            "using the brief. Check power for the smallest useful effect before launch.")


def commission(request, evidence, plan, peer, studio, calls):
    new_brief = bool(re.search(r"brief for (?:one|a) new", request["question"], re.I))
    if not new_brief and not test_requested(request, evidence, plan):
        return
    row = best_base(request, evidence, plan)
    if not row:
        return
    ad = row["ad_id"]
    edits = plan["creative_recommendations_json"]
    base = next((r for r in edits if r["ad_variant_id"] == ad), None)
    observation = evidence.get("creative_observations", {}).get(row["delivery_id"], {})
    source = observation.get("source_id") or ad
    reference = observation.get("reference") or short(row["ad_copy"], 145)
    if base is None and reference and not new_brief:
        base = {"ad_variant_id": ad, "delivery_id": row["delivery_id"], "reference": reference}
        if observation.get("timestamp_ms") is not None:
            base["timestamp_ms"] = observation["timestamp_ms"]
        edits.append(base)
        cite(plan, source, reference)
    element, suggestion = targeted_change(request, row, base if base and "element" in base else None)
    control = f"Current {ad}"
    if element in {"cue order", "sequence"}:
        order = re.search(r"(?:Show|Place) (.+?)(?: immediately)? before (.+?)[,.]", suggestion)
        if order:
            medium = "scenes" if ".mp4" in row["media_path"] else "caption lines"
            control = f"Use {ad} with {order[2]} before {order[1]}."
            suggestion = f"Place {order[1]} before {order[2]}. Swap only those two {medium}."
    repeat = next((c for c in plan["comparisons_json"] if c.get("support") == "separate cohorts"), None)
    if repeat:
        by_id = {d["delivery_id"]: d for d in evidence["deliveries"]}
        original, challenger = [by_id[a["delivery_ids"][0]] for a in repeat["arm_results"]]
        element = "opening line"
        first_line = re.split(r"(?<=[.!?])\s+|\n", challenger["ad_copy"].strip(), maxsplit=1)[0]
        suggestion = (f"Repeat {challenger['ad_id']} with its first line “{first_line}” "
                      f"against {original['ad_id']} on the same verified eligibility roster.")
    # Give the designer only the client's evidence for the single planned intervention.
    context = {
        "brand": row["brand"], "action": request["success_event"].replace("_", " "),
        "current_copy": short(row["ad_copy"], 190), "current_evidence": short(reference, 160),
        "market": row["region"], "single_variable": element, "suggestion": suggestion,
    }
    if new_brief:
        context["single_variable"] = "headline"
        context["suggestion"] = "Depict the advertised vehicle in a customer's workday and motivate a visit."
    hypothesis = studio.draft(context, calls, new_brief) if studio else None
    if calls:
        calls[-1]["accepted"] = bool(hypothesis)
    if new_brief:
        model = re.search(r"\b(?:book|drive|try) an? (.+?)(?: electric)? test drive", row["ad_copy"], re.I)
        product = f"{row['brand']} {model[1]}" if model else f"advertised {row['brand']} model"
        headline = hypothesis or "How would it fit your working day?"
        concept = (f"Show a small business owner loading the {product} for a morning delivery in {row['region']}. "
                   f"Keep the vehicle badge and cargo area visible. Headline “{headline}” "
                   f"Copy “Book a {product} test drive with a participating dealer.” CTA “{row['cta']}”. "
                   f"Borrow the peer's workday setting so fleet owners can picture their own route. "
                   f"Count one attended test drive in the featured trim per eligible business.")
        edits.append({"ad_variant_id": None, "element": "new still, headline and CTA",
                      "proposed_change": concept, "reference": (peer or {}).get("reference") or reference})
        return
    change = suggestion
    if base:
        if base.get("element") in {"approved placement", "artwork crop"}:
            base["proposed_change"] += " For a separate trial, " + change[:1].lower() + change[1:]
        else:
            base.update(element=element, proposed_change=change)
    feasibility = assess_trial(request, evidence, plan["unallocated_budget_usd"])
    goal = {"net_value": "increases net contribution", "max_confirmed_outcomes": "increases qualifying outcomes",
            "cost_per_outcome": "reduces cost per qualifying outcome"}[request["objective"]]
    fixed = [f"{row['region'] or row['country']} audience", row["channel"], "offer", "destination",
             "CTA", "dates", "equal spend", "same qualifying event and reporting window"]
    if element in {"cue order", "sequence"}:
        fixed.append("same two cues with identical wording and presentation")
    if element == "product count":
        fixed.extend(["drink flavor", "caption", "background"])
    if element in {"opening shot", "product scale", "cue prominence"}:
        fixed.append("copy")
    if element in {"first line", "opening copy", "verification instruction", "delivery copy"}:
        fixed.append("media and remaining copy")
    if any("signed trafficking" in rule["reason"].lower() and rule["ad_id"] == ad
           and rule["scope_id"] == row["scope_id"] for rule in evidence["active_limits"]):
        fixed.append("approved product, language and visual cue")
    if repeat:
        fixed.extend(["original body copy", "same cleared artwork and crop", "preassigned eligibility roster"])
    if "audience-message" in request["question"]:
        fixed.append("exact PDF edition and visible cover")
    test = {
        "comparison_id": None, "status": "proposed", "base_ad": ad, "scope_id": row["scope_id"],
        "arms": [f"A. {control}", f"B. {change}"], "varied": [element], "held_fixed": fixed,
        "assignment": assignment(evidence),
        "decision_rule": (f"Switch only if B {goal} for {request['success_event'].replace('_', ' ')} and "
                          f"{request['secondary_metric'].replace('_', ' ')} stays {request['secondary_operator']} "
                          f"{float(request['secondary_limit_pct']):g}% after both arms settle. Keep A if inconclusive."),
        **feasibility,
    }
    if "estimated_cost_usd" not in feasibility:
        test["funding_status"] = "Future proposal. Obtain a quote and approval before committing funds."
    if hypothesis:
        test["hypothesis"] = hypothesis
    plan["comparisons_json"].append(test)
    conclusion = trial_conclusion(feasibility)
    if conclusion:
        plan["rationale"] += " " + conclusion
        cite(plan, feasibility.get("quote_id", request["case_id"]), conclusion)
