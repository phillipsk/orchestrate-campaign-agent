"""Check high-impact contradictions in the creative draft and its proposed experiment."""

import re

from specialists import grounded_premise


PROMISE = re.compile(
    r"\b(?:guarantee[ds]?|guaranteeing|promis(?:e[sd]?|ing)|risk[- ]free|money[- ]back|certain to|"
    r"delivered (?:straight )?to (?:your|their|the) door|instant(?:ly)?|"
    r"(?:will|always) (?:increase|boost|double|convert|deliver|improve|ensure|generate|win)|"
    r"(?:double|triple) (?:your )?(?:sales|conversions|orders|revenue))\b", re.I
)
INCENTIVE = re.compile(
    r"\b(?:sale|discounts?|coupon|promo code|grants?|rebate|cashback|sale price|limited[- ]time|"
    r"free(?: (?:shipping|delivery|trial|gift|subscription|upgrade))?|"
    r"complimentary|no cost|half price|buy one get one|two for one|exclusive|unlimited|"
    r"(?:\d+(?:\.\d+)?|one|two|five|ten|twenty|fifty|hundred) (?:dollars?|euros?|pounds?|"
    r"cents?|USD|GBP|EUR|INR|percent off))\b|"
    r"[$£€₹]\s?\d[\d,.]*\d?\b|\d+(?:\.\d+)?%\s*(?:off|savings?)?", re.I
)
EDIT = (
    r"(?:chang(?:e|ing)|replac(?:e|ing)|rewrit(?:e|ing)|swapp?ing|swap|switch|modify|remove|"
    r"update|alter|introduce|add|expand|raise|cut|lower|translate|move|redirect|retarget|new|different|"
    r"revise|amend|adjust|set|edit)"
)
FIXED = (
    r"(?:cta|call[- ]to[- ]action|button|offer|discount|destination|landing page|url|price|prices|pricing|"
    r"location|market|audience|targeting|language|placement|spend|budget|dates|reporting window)"
)
CONTRADICTION = re.compile(
    rf"\b{EDIT}\s+(?:(?:the|this|our|current|existing|original|another|new|a|an|only|to|your|campaign)\s+){{0,4}}"
    rf"{FIXED}\b|\b{FIXED}\s+(?:is now|changes? to|should (?:become|change)|instead of|must change)\b|"
    r"\b(?:translate|retarget|or fewer|no change|without eligibility)\b", re.I
)
QUOTED_CTA = re.compile(
    r"""\b(?:cta|button|call[- ]to[- ]action)\s*(?:reads?|says?|is|to|:|=)?\s*["“‘']([^"”’']+)["”’']""",
    re.I,
)
HOLD = re.compile(r"\b(?:hold|defer|reject|pause|cancel|do not run|do not launch)\b", re.I)
DOUBLE_MODAL = re.compile(r"\b(?:could|may|might|would|should)\s+(?:could|may|might|would|should)\b", re.I)


def draft_supported(text, row, evidence):
    """Only the approved creative can substantiate prices and incentives. Budget text cannot."""
    if not text.strip():
        return False
    observation = evidence.get("creative_observations", {}).get(row["delivery_id"], {})
    instruction = observation.get("reason")
    if instruction:
        text = text.replace(instruction, "")
    if PROMISE.search(text) or DOUBLE_MODAL.search(text):
        return False
    if any(value.strip().casefold() != (row["cta"] or "").casefold() for value in QUOTED_CTA.findall(text)):
        return False
    # Preserve explicit instructions to keep a fixed attribute intact.
    affirmative = re.sub(
        rf"\b(?:do not|without|never|avoid|don't)\s+{EDIT}\b", "", text, flags=re.I
    )
    if CONTRADICTION.search(affirmative):
        return False
    facts = [row["ad_copy"] or "", row["cta"] or ""]
    facts.append(observation.get("reference", ""))
    allowed = {value.casefold().strip() for value in INCENTIVE.findall(" ".join(facts))}
    if re.search(r"\b(?:crop|top)\b", text, re.I):
        directive = observation.get("reason", "")
        allowed.update(re.findall(r"top (\d+%)", directive, re.I))
    return all(value.casefold().strip() in allowed for value in INCENTIVE.findall(text))


def follows_order(question, treatment):
    """Recognize requested sequencing, including an explicit leading cue."""
    if re.search(r"(?:leading with compatibility|phone model before picking a colour)", question, re.I):
        return bool(re.search(r"(?:phone[ -]model|compatibility)[^.]*\bbefore\b[^.]*\bcolou?r\b",
                              treatment, re.I))
    draft = re.search(r"""draft creative question is [‘“"'](.+?)[’”"']""", question, re.I)
    if draft and re.search(r"\b(?:store|parlour|location) name first\b", draft[1], re.I):
        return bool(re.search(r"\b(?:store|parlour|location) name (?:first|before [^.]*invitation)\b",
                              treatment, re.I))
    if not draft or not re.search(r"\bbefore\b", draft[1], re.I):
        return True

    def parts(text):
        stop = {"the", "should", "could", "show", "shown", "appear", "place", "immediately"}
        return [set(re.findall(r"\b\w{3,}\b", side)) - stop
                for side in re.split(r"\bbefore\b", text.casefold(), maxsplit=1)]

    requested, proposed = parts(draft[1]), parts(treatment)
    return len(proposed) == 2 and all(a & b for a, b in zip(requested, proposed))


def contrast_supported(request, row, test, edits, approval):
    """Test the treatment itself, independently of its A/B label and declared variable."""
    def content(arm):
        arm = re.sub(r"^\s*(?:arm\s+)?[AB]\s*[.):-]\s*", "", arm, flags=re.I)
        return " ".join(re.findall(r"\w+", arm.casefold()))

    a, b = map(content, test["arms"])
    if not a or not b or a == b or b == content(row["ad_copy"] or ""):
        return False
    if re.search(r"\b(?:keep unchanged|identical to (?:a|control)|same as (?:a|control))\b", b):
        return False
    if any(arm.count("“") != arm.count("”") for arm in test["arms"]):
        return False
    treatment = test["arms"][1]
    variable = test["varied"][0].casefold()
    if variable in {"cue order", "sequence"}:
        order = re.match(r"B\. Place (.+?) before (.+?)\.", treatment)
        if not order or content(order[1]) == content(order[2]):
            return False
        reverse = content(f"{order[2]} before {order[1]}")
        if reverse not in a or "prepared" not in a:
            return False
        reason = next((edit["reason"] for edit in edits if edit["ad_variant_id"] == row["ad_id"]), "")
        if reverse not in content(reason) or "existing execution as the control" in reason.casefold():
            return False
    preview = test.get("preflight", "").casefold()
    if variable == "cue prominence" and row["media_path"].lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        border = "border" in b and "margin" in b
        backdrop = "background" in b and "darken" in b
        if ("duration" in b or not (border or backdrop) or "preserve" not in b
                or "preview" not in preview or "defer" not in preview
                or re.search(r"\b(crop|resize|recolor|cover|obscure)\b", b)):
            return False
    if variable == "line break":
        if ("break" not in b or "preview" not in preview or "complete offer" not in preview
                or "defer" not in preview or "?" not in (row["ad_copy"] or "")):
            return False
    if "selector" in approval.casefold() and variable == "cue prominence":
        if ("selector" not in b or "background" not in b or "preserve" not in b
                or re.search(r"\b(?:omit|hide|remove|obscure|replace)\b", b)
                or "selector" not in preview or "preview" not in preview):
            return False
    elif variable == "cue prominence" and row["media_path"].lower().endswith(".mp4"):
        if "duration" not in b or not all(term in preview for term in ("preview", "same interval", "defer")):
            return False
    # Check that a more specific customer question is measurable even if the
    # campaign's qualifying outcome credits an entire range of products.
    category = re.search(r"featured_(.+)_order$", request["success_event"])
    if category:
        product = re.search(r"\b(?:a|an|the) ([\w-]+) " + re.escape(category[1].replace("_", " ")) +
                            r" order\b", request["question"].lower())
        if product and product[1] != "featured" and product[1] in (row["ad_copy"] or "").lower():
            note = test.get("measurement", "").casefold()
            if not all(word in note for word in (product[1], "per arm", "order id", "mixed", "sku", "unresolved")):
                return False
    return True


def creative_terms(request, evidence, plan):
    rows = [row for row in evidence["deliveries"] if row["eligible"]]
    clearances = evidence.get("creative_eligibility", {})
    for edit in plan["creative_recommendations_json"]:
        body = edit["proposed_change"]
        if edit["ad_variant_id"] is None:
            if not re.search(r"\bbrief for (?:one|a) new\b", request["question"], re.I):
                return False
            # A brief may borrow a peer's visual motif, never the peer's offer or CTA.
            if not QUOTED_CTA.search(body) or not any(draft_supported(body, row, evidence) for row in rows):
                return False
            continue
        base = next((row for row in rows if row["ad_id"] == edit["ad_variant_id"]
                     and row["delivery_id"] == edit.get("delivery_id", row["delivery_id"])), None)
        if not base or not draft_supported(body, base, evidence):
            return False
        if not clearances.get(base["delivery_id"], {}).get("allowed", True) and not HOLD.search(body):
            return False
    for test in plan["comparisons_json"]:
        if test["status"] != "proposed":
            continue
        candidates = [row for row in rows if row["ad_id"] == test["base_ad"] and row["scope_id"] == test["scope_id"]]
        if not candidates or any(not clearances.get(row["delivery_id"], {}).get("allowed", True) for row in candidates):
            return False
        fixed = {name.casefold() for name in test["held_fixed"]}
        varied = {name.casefold() for name in test["varied"]}
        if not {"cta", "offer", "destination"} <= fixed or fixed & varied or len(varied) != 1:
            return False
        if test["base_ad"] not in test["arms"][0] or not draft_supported(test["arms"][0], candidates[0], evidence):
            return False
        treatment = test["arms"][1]
        approval = clearances.get(candidates[0]["delivery_id"], {}).get("reason", "")
        if not contrast_supported(request, candidates[0], test, plan["creative_recommendations_json"], approval):
            return False
        if HOLD.search(treatment):
            return False
        if not follows_order(request["question"], treatment):
            return False
        if "copy" in fixed and re.search(rf"\b{EDIT} (?:the )?(?:headline|copy|caption)\b", treatment, re.I):
            return False
        if "hypothesis" in test and (not draft_supported(test["hypothesis"], candidates[0], evidence)
                                     or not grounded_premise(test["hypothesis"], candidates[0]["ad_copy"] or "",
                                                             candidates[0]["audience"])):
            return False
        if not draft_supported(treatment, candidates[0], evidence):
            return False
    return True


def media_coverage(request, evidence, plan):
    """Where the answer depends on assets, require observed inputs for the actual placement."""
    question = request["question"].lower()
    visual = re.search(
        r"\b(?:timestamp|footage|artwork|photo|still[- ]image|played|opening shot|opening-shot|"
        r"video|image|on screen|visual cue|clip|video segment|screen|creative brief|peer creative|"
        r"product crop|close-up|framing|gallery|opening scene|shot)\b", question
    )
    tested = {delivery for test in plan["comparisons_json"]
              if test["status"] == "analyzed" and any(x in test["varied"] for x in ("creative asset", "served playback window"))
              for arm in test["arm_results"] for delivery in arm["delivery_ids"]}
    approvals = evidence.get("creative_eligibility", {})
    # A missing review must never silently turn a restricted placement into open inventory.
    restricted = {
        rule["scope_id"] for rule in evidence["active_limits"]
        if re.search(r"placement sign-off|signed trafficking handoff|cleared render", rule["reason"], re.I)
    }
    common = re.search(r"store address|placement approval requires", question)
    required = {
        row["delivery_id"] for row in evidence["deliveries"]
        if row["eligible"] and (common or row["scope_id"] in restricted)
    }
    if not required <= approvals.keys():
        return False
    notes = evidence.get("creative_observations", {})
    if any(notes.get(key) != item or type(item["allowed"]) is not bool for key, item in approvals.items()):
        return False
    media = evidence.get("media", {})
    for row in evidence["deliveries"] + evidence.get("peer_deliveries", []):
        key = row["delivery_id"]
        needed = key in approvals or key in tested or (visual and (row["eligible"] or row["ad_source"] == "peer"))
        if not needed:
            continue
        for path in row["media_path"].splitlines():
            observations = media.get(path.strip(), [])
            if not observations:
                return False
            if path.lower().endswith(".mp4") and row["segments"]:
                if not any(
                    f["seconds"] is not None and
                    segment["segment_start_ms"] <= round(f["seconds"] * 1000) < segment["segment_end_ms"]
                    for segment in row["segments"] for f in observations
                ):
                    return False
    return True
