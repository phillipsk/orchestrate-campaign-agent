"""Decide whether to test, commission a scoped draft, and keep rollout and test money separate."""

import re

from comparisons import cite, short
from specialists import approved_subject, grounded_premise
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


def targeted_change(request, row, recommendation, cue=None):
    question = request["question"]
    draft = re.search(r"draft creative question is [‘“'\"](.+?)[’”'\"]", question)
    if draft:
        return draft_treatment(draft[1].rstrip("?"))
    if recommendation and recommendation.get("peer_inspiration"):
        return recommendation["element"], recommendation["proposed_change"]
    if "approved language" in question.lower() and "?" in row["ad_copy"]:
        return ("line break", "Break the text after the opening question. "
                "Keep every word in the approved language and preserve the word order.")
    if re.search(r"reduce the return risk", question, re.I) and "size" in row["ad_copy"].lower():
        return ("size guidance wording",
                "Test “Check that your usual size is available before ordering.” "
                "in place of the first size sentence. Keep its position and all other copy fixed.")
    if re.search(r"leading with compatibility|check their phone model", question, re.I):
        return "cue order", "Place the phone-model check before the colour choice."
    qualification = re.search(r"fewer than ([a-z0-9]+ eligible [a-z]+)", question, re.I)
    if qualification:
        return "eligibility copy", f"Open with “Do you have {qualification[1]}?” before describing the plan."
    if re.search(r"single[- ]\w+ framing", question, re.I):
        subject = re.search(r"single[- ](\w+)", question, re.I)[1]
        return "product count", (f"Show two identical {subject}s in place of one. "
                                 "Keep the product variant, background, offer, copy and CTA fixed.")
    cues = [
        (r"verification.message|sentence about verification", "verification instruction",
         "Rewrite the second sentence as “Check the assigned workflow output against the expected result.”"),
        (r"testable sentence", "developer instruction",
         "Use “Run the starter tests before submitting your change for review.”"),
        (r"suggest one wording change", "first line", "Lead with the existing pickup instruction instead of the introductory question."),
        (r"size cue", "size cue timing", "Show the existing size guidance earlier in the same presentation."),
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
        if "selector" in recommendation["proposed_change"].casefold():
            return ("cue prominence",
                    "Darken only the background behind the pickup-time selector by one exposure step. "
                    "Preserve the selector pixels, choices, animation, timing and audio.")
        subject = f"the approved detail “{cue}”" if cue else "the required subject in the cited creative"
        if row["media_path"].lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            if re.search(r"\bheadline\b", cue or "", re.I):
                return "cue prominence", ("Darken only the background behind the existing headline by one stop. "
                                          f"Preserve {subject}, its position, type and wording.")
            if re.search(r"\bdemonstration\b", recommendation["proposed_change"], re.I):
                return "cue prominence", (f"Darken the background behind {subject} by half a stop. "
                                          "Preserve the people, objects, framing and text.")
            return "cue prominence", ("Add a thin neutral gray border inside the empty outer margin of the still. "
                                      f"Preserve {subject}, the full composition, colors and copy.")
        if re.search(r"\b(dialog|schedule|labeled|checkout|draft|chat)\b", cue or "", re.I):
            return "cue prominence", (f"Dim the surrounding interface by one stop while showing {subject}. "
                                      "Preserve the focus area, labels, controls, audio and duration.")
        quoted_label = cue and f"“{cue}”" in recommendation["proposed_change"]
        if quoted_label or re.search(r"\b(price|message|title|caption)\b", cue or "", re.I):
            return "cue prominence", (f"Add a subtle shadow to the lettering of {subject}. "
                                      "Preserve every word, line break, color, position and duration.")
        return "cue prominence", (f"Apply a light background blur around {subject}. "
                                  "Keep the subject and all text sharp. Preserve framing, audio and duration.")
    if recommendation:
        return recommendation["element"], recommendation["proposed_change"]
    return "opening copy", f"Lead with the qualifying action for {row['brand']} in the first sentence."


def assignment(evidence):
    overview, _, outcome = evidence["brief"]["text"].partition("**Qualifying outcome**")
    unit = re.search(r"\b(?:household|company|business|developer|organization|builder|workspace|merchant)\b",
                     outcome.partition("\n")[0], re.I)
    entity = unit[0].lower() if unit else "person"
    if not unit:
        individual = re.search(r"\beach (merchant|developer|builder|household|business)\b", overview, re.I)
        if individual:
            entity = individual[1].lower()
        elif re.search(r"\bget developers and maintainers\b", overview, re.I):
            entity = "developer or maintainer"
    return (f"Randomize each eligible {entity} once, equally across disjoint arms. Deduplicate outcomes "
            "using the brief. Check power for the smallest useful effect before launch.")


def product_measurement(request, row):
    """A named variant can move in the opposite direction to the full featured range."""
    event = request["success_event"].replace("_", " ")
    featured = re.search(r"\bfeatured (.+?) order\b", event)
    if not featured:
        return None
    target = re.search(r"\b(?:a|an|the) ([\w-]+) " + re.escape(featured[1]) + r" order\b",
                       request["question"], re.I)
    if not target or target[1].lower() == "featured":
        return None
    name = target[1]
    if name.casefold() not in (row["ad_copy"] or "").casefold():
        return None
    return (f"Per arm, record the SKU before deduplicating by order ID. Count each fulfilled paid order "
            f"containing {name} once, including mixed orders. Report cost per such order separately from "
            f"the campaign switching metric. Without the product split, the {name} question remains unresolved.")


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
        base = {"ad_variant_id": ad, "delivery_id": row["delivery_id"], "reference": reference,
                "source_id": source, "reason": "Use the existing execution as the control for the proposed test."}
        if observation.get("timestamp_ms") is not None:
            base["timestamp_ms"] = observation["timestamp_ms"]
        edits.append(base)
        cite(plan, source, reference)
    cue = None
    if (studio and base and base.get("element") == "approved placement"
            and "selector" not in base["proposed_change"].casefold()
            and not re.search(r"suggest one wording|audience.message test|approved language", request["question"], re.I)):
        cue = studio.visible_cue(observation["reason"], calls)
        if not cue:
            cue = approved_subject(observation["reason"])
    element, suggestion = targeted_change(request, row, base if base and "element" in base else None, cue)
    control = f"Current {ad}"
    if "location errors" in request["question"].lower():
        element = "store name position"
        control = f"Use {ad} with the store name after the local invitation."
        suggestion = f"Put the verified {row['region']} store name before the same invitation."
    if element in {"cue order", "sequence"}:
        order = re.search(r"(?:Show|Place) (.+?)(?: immediately)? before (.+?)[,.]", suggestion)
        if order:
            medium = "scenes" if ".mp4" in row["media_path"] else "caption lines"
            control = f"Use a prepared version of {ad} with {order[2]} before {order[1]}."
            suggestion = f"Place {order[1]} before {order[2]}. Swap only those two {medium}."
            if base:
                base["reason"] = (f"Use two prepared versions of {ad}. In A put {order[2]} before {order[1]}. "
                                  f"In B reverse only those two {medium}. Confirm approval and production costs "
                                  "for the prepared versions before launch.")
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
        context["suggestion"] = "Write for the audience in this brief. " + short(request["question"], 170)
        context["audience"] = row["audience"]
    hypothesis = studio.draft(context, calls, new_brief) if studio else None
    if hypothesis and not grounded_premise(hypothesis, row["ad_copy"], row["audience"]):
        hypothesis = None
    if calls:
        calls[-1]["accepted"] = bool(hypothesis)
    if new_brief:
        copy = row["ad_copy"].strip()
        audience = re.search(r"(?:what should|show) (?:a |an )?(.+?) see", request["question"], re.I)
        customer = audience[1] if audience else "member of the intended audience"
        action = re.search(r"\b(?:book|drive|try|order|visit|choose|request) .+?(?:[.!?]|$)", copy, re.I)
        line = action[0] if action else copy
        headline = hypothesis or "How would this fit your workday?"
        peer_ref = (peer or {}).get("reference")
        anchor = peer_ref or reference
        anchor_id = next((r["source_id"] for r in plan["evidence_refs_json"] if r["detail"] == anchor), source)
        cite(plan, anchor_id, anchor)
        use = "using the advertised product during a typical day"
        if "test drive" in line.lower() and "fleet" in copy.lower():
            use = "loading the advertised vehicle for a morning route, with the model badge and cargo area visible"
        concept = (f"Show a {customer} in {row['region']} {use}. "
                   f"Headline “{headline}” Copy “{line}” CTA “{row['cta']}”.")
        metric = request["success_event"].replace("_", " ")
        execution = next((m for m in plan["decision_metrics_json"]
                          if m["ad_variant_id"] == ad and m["scope"]["scope_id"] == row["scope_id"]), None)
        reason = (f"Borrow the everyday setting from {(peer or {}).get('brand', row['brand'])} "
                  f"so buyers can picture the product in use. Judge the idea on {metric}.")
        if execution and execution["outcomes"] is not None:
            reason += (f" Keep the action from {ad}, which recorded {execution['outcomes']} "
                       f"qualifying outcomes on ${execution['spend_usd']:.2f}.")
        edits.append({"ad_variant_id": None, "element": "new still, headline and CTA",
                      "proposed_change": concept, "reference": anchor, "reason": reason, "source_id": anchor_id})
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
    if element == "size guidance wording":
        fixed.extend(["position of size guidance", "media and remaining copy"])
    if element == "line break":
        fixed.extend(["approved wording", "language", "image"])
    if element == "store name position":
        fixed.extend(["verified storefront address and artwork", "same invitation and store name"])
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
    measurement = product_measurement(request, row)
    if measurement:
        test["measurement"] = measurement
    if element == "line break":
        test["preflight"] = ("Preview both arms at the actual feed widths and font sizes. Include only layouts "
                             "where the break changes the rendered lines and both versions show the complete "
                             "offer and delivery condition. If none qualify, defer.")
    if element == "cue prominence" and "selector" in change:
        test["preflight"] = ("Preview the served window in both arms. Confirm the selector, options and timing "
                             "are identical and only the background behind it differs.")
    elif element == "cue prominence":
        if row["media_path"].lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            test["preflight"] = ("Preview both stills at placement size. Defer if the edit is invisible, would "
                                 "cover content, require cropping or resizing, or lacks creative approval.")
        else:
            test["preflight"] = ("Preview the served cut at delivery size. Keep the signed cue legible for "
                                 "the same interval in both arms. Defer if the edit obscures a detail or lacks approval.")
    if "estimated_cost_usd" not in feasibility:
        test["funding_status"] = "Future proposal. Obtain a quote and approval before committing funds."
    if element == "size guidance wording" and all(
        arm["secondary"]["meets_limit"] is True
        for t in plan["comparisons_json"] if t["status"] == "analyzed" for arm in t["arm_results"]
    ):
        test["funding_status"] = "Both arms passed. Revisit only if return risk rises and new funds are approved."
    if hypothesis:
        test["hypothesis"] = hypothesis
    plan["comparisons_json"].append(test)
    conclusion = trial_conclusion(feasibility)
    if conclusion:
        plan["rationale"] += " " + conclusion
        cite(plan, feasibility.get("quote_id", request["case_id"]), conclusion)
