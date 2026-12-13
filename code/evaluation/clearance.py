"""Validate placement decisions against signed source rows and recorded perception."""

import math
import re

from evaluation.sources import latest_limits
from placement import _observe, requirements, served_frames, timestamp
from scenes import NEUTRAL, actor_query, scene_query, scene_score


def _ocr_supported(directive, item):
    """Check citation meaning separately from the planner's OCR line ranking."""
    reference = item["reference"]
    if "Address from OCR" in reference:
        address = re.search(r"Address from OCR “([^”]+)”", reference)
        if not address or not re.search(r"[^\W\d_][ -]+\d{5,6}\s*(?:/|$)", address[1]):
            return False
    section = re.search(r"\b([\w-]+) section visible\b", directive, re.I)
    if item["allowed"] and section:
        screen = re.search(r"On-screen text “([^”]+)”", reference)
        if not screen or section[1].casefold() not in screen[1].casefold():
            return False
    return True


def _scene_supported(row, directive, item, media):
    """Audit the cited moment itself, independently of planner frame selection."""
    query = scene_query(directive, row["brand"])
    if not query:
        return True
    if query.rstrip(".") not in item["reference"]:
        return False
    for path, frame in served_frames(row, media):
        stamp = frame["seconds"]
        if path != item["source_id"] or item["timestamp_ms"] != (None if stamp is None else round(1000 * stamp)):
            continue
        if stamp is not None and f" at {timestamp(stamp)}" not in item["reference"]:
            continue
        score = scene_score(path, frame, query)
        if score is None or not math.isfinite(score):
            return False
        neutral = frame["scene"]["scores"][NEUTRAL]
        if not math.isfinite(neutral) or score - neutral < 4 or score < -4:
            return False
        if score < 0 and not frame.get("faces"):
            return False
        actor = actor_query(query)
        if actor:
            if stamp is None or not frame.get("faces") or "people" not in frame["labels"] or score < 0:
                return False
            # Resolve the exact second citation independently of the
            # planner's frame selection. Do not accept a different cut.
            for name, context in served_frames(row, media):
                earlier = context["seconds"]
                if name != path or earlier is None or not stamp - 1 <= earlier < stamp:
                    continue
                if f"“{actor.rstrip('.')}” at {timestamp(earlier)}" not in item["reference"]:
                    continue
                value = scene_score(name, context, actor)
                if (value is not None and math.isfinite(value) and context.get("faces")
                        and "people" in context["labels"] and value - context["scene"]["scores"][NEUTRAL] >= 4):
                    break
            else:
                return False
        if "caption" in query:
            words = re.findall(r"\b(\w+) caption\b", query)
            if not words or not all(word in " ".join(frame["text"]).casefold() for word in words):
                return False
        return True
    return False


def verify_clearance(request, source, evidence, plan):
    """Rebuild every restriction before accepting the trace's eligibility map.

    Use the audit database's effective terms, deliveries, raw OCR, tags and
    image-model observations. The evidence rule is shared with the planner.
    The audit independently checks the funded pairs, exact witness in the
    client recommendation and scene support at the cited timestamp.
    """
    limits = latest_limits(source["limits"])
    common, rules = requirements(request, {"active_limits": list(limits.values())})
    claimed = evidence.get("creative_eligibility", {})
    funded = {(a["scope"]["scope_id"], a["ad_variant_id"]) for a in plan["allocations_json"]}
    media = evidence.get("media", {})
    expected = {}
    for row in source["deliveries"]:
        key = row["scope_id"], row["ad_id"]
        directive = rules.get(key, common)
        if not directive or not row["eligible"]:
            continue
        delivery = row["delivery_id"]
        item = _observe(row, directive, request["question"], media, bool(common))
        expected[delivery] = item
        if not _ocr_supported(directive, item):
            return False
        if item["allowed"]:
            if not _scene_supported(row, directive, item, media):
                return False
        elif key in funded:
            return False
    if expected != claimed:
        return False
    for edit in plan["creative_recommendations_json"]:
        item = expected.get(edit.get("delivery_id"))
        if item and edit["reference"] != item["reference"]:
            # A proposed edit can cite a different, better-performing segment
            # of the same approved asset. creative_support validates that frame.
            if edit["element"] != "opening shot" or not edit["reference"].startswith(item["source_id"] + " at "):
                return False
    return True
