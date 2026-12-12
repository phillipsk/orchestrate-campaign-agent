"""Check signed placement requirements using observed assets, copy and button text.

Track hard format restrictions separately from visual/text evidence. For competing
variants, rank observed cues against the same current directive. No catalog names,
asset filenames or ad identifiers are used as evidence for a visual match.
"""

from collections import defaultdict
import re


def media_files(row):
    """A gallery stores one media path per line in display order."""
    return [name.strip() for name in row["media_path"].splitlines() if name.strip()]


def served_frames(row, inspected):
    for name in media_files(row):
        for frame in inspected.get(name, ()):
            stamp = frame["seconds"]
            if stamp is None or not row.get("segments") or any(
                segment["segment_start_ms"] <= round(stamp * 1000) < segment["segment_end_ms"]
                for segment in row["segments"]
            ):
                yield name, frame


def timestamp(seconds):
    minutes, remainder = divmod(seconds, 60)
    return f"{int(minutes):02d}:{remainder:06.3f}"


def window(row):
    segments = row.get("segments")
    if not segments:
        return None
    return (
        min(s["segment_start_ms"] for s in segments) / 1000,
        max(s["segment_end_ms"] for s in segments) / 1000,
    )


# Terms that describe how an approval is worded, rather than the creative itself.
STOP = set("""
the and use with this that must only these have has show shows shown visible visibly
image artwork creative slot placement ad version requires required reserve reserved
needs include supplied still approved inventory claim signed current unit both they
your keep copy caption words wording display serve served for view when before every
actual from signed flight look first last explanation message slot newly actual each
its any then other use on include screen new legible reading readable retain will
next know where make between card how must once after booking offered lead public
are sales already are full offer carry can held keep same itself all able request
exact opening this that video shot picture edited only match matching should into
window actual appear part color uses edition existing lines product what take you
""".split())


def words(text):
    """Normalize punctuation and common inflections in copy, OCR and object tags."""
    terms = set()
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in STOP or len(word) < 3:
            continue
        if word.endswith("ing") and len(word) > 6:
            word = word[:-3]
        elif word.endswith("se") and len(word) > 5:
            word = word[:-1]
        elif word.endswith("ed") and len(word) > 6:
            word = word[:-2]
        elif word.endswith("s") and len(word) > 4:
            word = word[:-1]
        terms.add(word)
    return terms


def approval_clauses(directive):
    positive, negative = [], []
    for clause in re.split(r"(?<=[.!?])\s+|,?\s+(?=with no\b)|,\s+(?=not\b)", directive):
        if re.search(r"\b(?:cannot|no|not|insufficient|outside|excluded|separately)\b", clause, re.I):
            negative.append(clause)
        else:
            positive.append(clause)
    return words(" ".join(positive)), words(" ".join(negative))


def requirements(request, evidence):
    """Extract the most recent signed creative rule per placement."""
    explicit = re.search(r"placement approval requires (?:the shipped creative to use )?([^.?]+)",
                         request["question"], re.I)
    generic = explicit.group(1) if explicit else ""
    if "store address" in request["question"].lower():
        generic = " ".join(sentence for sentence in re.split(r"(?<=[.?!]) ", request["question"])
                           if re.search(r"must run in full|placement crop|store address", sentence, re.I))
    directives = {}
    for limit in evidence.get("active_limits", evidence.get("limits", ())):
        reason = limit["reason"]
        if "Signed trafficking handoff" in reason:
            reason = reason.partition("placement. ")[2].partition("The approved package")[0].strip()
        elif "placement sign-off." in reason:
            reason = reason.partition("placement sign-off. ")[2]
        elif not re.search(r"cleared render|placement is for|artwork must|needs the caption|"
                           r"paid unit accepts|safely show|video clearance|graphic cut|swipe inventory|"
                           r"pickup card must|caption-only placement|talent window|direct-booking flight",
                           reason, re.I):
            continue
        directives[limit["scope_id"], limit["ad_id"]] = reason
    return generic, directives


def _visual_terms(frame):
    """Map observable features to terms that commonly describe placement content."""
    labels = " ".join(frame["labels"]).replace("_", " ")
    text = " ".join(frame["text"])
    tags = words(text + " " + labels)
    colors = frame.get("colors", {})
    if colors.get("dark", 0) > .6:
        tags.update(("black", "dark"))
    if colors.get("light", 0) > .6:
        tags.update(("light", "white", "silver"))
    for color in ("blue", "green", "purple"):
        if colors.get(color, 0) > .2:
            tags.add(color)
    if "screenshot" in labels and re.search(r"payment method|pay with|cardholder", text, re.I):
        tags.add("checkout")
    if frame.get("faces", 0) > 1:
        tags.update(("family", "group", "shared"))
    elif frame.get("faces"):
        tags.update(("presenter", "solo", "interview"))
        if any(term in labels for term in ("luggage", "vehicle", "train")):
            tags.add("rider")
    if "tableware" in labels or "table" in labels.split():
        tags.add("meal")
    if "computer" in labels:
        tags.add("laptop")
    if "wood" in labels:
        tags.update(("furniture", "dresser"))
    if "screenshot" in labels and re.search(r"[:.]\d\d\s*[AP]M", text, re.I):
        tags.update(("time", "trigger"))
    if "screenshot" in labels and re.search(r"(?:mon|tue|wed|thu|fri|sat|sun)\b", text, re.I):
        tags.add("weekly")
    if re.search(r"\$\s*\d+", text):
        tags.add("price")
    if re.search(r"\b4 lines?\b", text, re.I):
        tags.add("four")
    if frame["text"]:
        tags.add("headline")
    return tags


def _format_mismatch(row, directive, frames):
    """Check explicit media, timing, language and destination constraints."""
    names = media_files(row)
    lower = directive.lower()
    copy = row.get("ad_copy") or ""
    if "caption-only" in lower and names:
        return "This placement excludes attachments."
    if "exactly one image" in lower and len(names) != 1:
        return "The placement accepts a single still."
    if "gallery" in lower and len(names) <= 1:
        return "A stand-alone image cannot fill a gallery placement."
    if "video clearance" in lower and not any(name.lower().endswith(".mp4") for name in names):
        return "Video required."
    for cta in ("Learn More", "Book Now", "Request a demo", "Install Now"):
        if cta.lower() in lower and (row["cta"] or "").lower() != cta.lower():
            return f"The destination requires {cta}."
    if "body copy" in lower:
        telugu = bool(re.search(r"[\u0c00-\u0c7f]", copy))
        if "telugu body copy" in lower and not telugu:
            return "The approved language must appear in the body copy."
        if "english body copy" in lower and (telugu or not re.search("[a-zA-Z]", copy)):
            return "English body copy required."
    duration = re.search(r"maximum (\d+(?:\.\d+)?)[ -]second", lower)
    if duration:
        bounds = window(row)
        if not bounds or bounds[1] - bounds[0] > float(duration[1]):
            return f"The delivery must fit {duration[1]} seconds."
    if names and not frames and "body copy" not in lower:
        return "The required artwork could not be verified."
    if "out of frame" in lower and "laptop" in lower and any(
        "computer" in frame["labels"] for _, frame in frames
    ):
        return "A computer is visible in a shot requiring it out of frame."
    return ""


def _describe(frame, positive):
    text = frame["text"]
    # Show the lines most closely tied to the request, in their reading order.
    best = sorted(range(len(text)), key=lambda i: -len(words(text[i]) & positive))[:4]
    fragments = [text[i][:90] for i in sorted(best)]
    detail = []
    if fragments:
        detail.append("On-screen text “" + " / ".join(fragments) + "”")
    if frame["labels"]:
        detail.append("visual tags " + ", ".join(frame["labels"][:6]).replace("_", " "))
    if frame.get("faces"):
        detail.append(f"detected faces {frame['faces']}")
    colors = [(key, value) for key, value in sorted(frame.get("colors", {}).items()) if value >= .1]
    if colors:
        detail.append("central color coverage " + ", ".join(f"{k} {v:.0%}" for k, v in colors))
    return ". ".join(detail)


def _best_frame(row, frames, directive, positive, negative):
    """Prefer a legible match in the served cut over incidental fine print."""
    profile = "side" in positive and "side" not in negative
    bounds = window(row)

    def relevance(pair):
        frame = pair[1]
        tags = _visual_terms(frame)
        overlap = len(positive & tags) - len(negative & tags)
        # Avoid treating a blue sky as evidence of a blue product.
        color = sum(p for key, p in frame.get("colors", {}).items()
                    if key in positive and key + "_sky" not in frame["labels"])
        headline = max((len(words(line) & positive) / max(1, len(words(line)))
                        for line in frame["text"]), default=0)
        if profile and bounds:
            # Prominent profiles are less likely to generate frontal face boxes.
            # Prefer a central shot, avoiding the cuts at the window edges.
            overlap += int(not frame.get("faces") and "people" in tags)
            center = sum(bounds) / 2
            return overlap + color, -abs(frame["seconds"] - center)
        return overlap + color, headline, len(words(" ".join(frame["text"])) & positive)

    name, frame = max(frames, key=relevance)
    return name, frame, relevance((name, frame))[0]


def _observe(row, directive, question, inspected, compare_copy):
    name = row["ad_id"]
    copy, cta = row["ad_copy"] or "", row["cta"] or ""
    reference = copy or cta
    frames = list(served_frames(row, inspected))
    mismatch = _format_mismatch(row, directive, frames) if directive else ""
    positive, negative = approval_clauses(directive or question)
    copy_tags = words(copy + " " + cta)
    score = 0
    if compare_copy or not frames or "caption" in directive.lower():
        score = len(copy_tags & positive) - len(copy_tags & negative)
    if "body copy" in directive.lower():
        score = int(not mismatch)
        if row.get("language"):
            reference += f". Audience language setting {row['language']}. CTA “{cta}”."

    if "caption-only" in directive.lower() and not frames and copy:
        score = 1
    millis = None
    if frames and "body copy" not in directive.lower():
        if re.search(r"(?:opening|first) second\b|opening shot", directive, re.I):
            start = (window(row) or (0,))[0]
            frames = [(path, f) for path, f in frames if f["seconds"] is None or f["seconds"] < start + 1]
            if not frames:
                mismatch = "Opening second unavailable."
        if frames:
            name, frame, weight = _best_frame(row, frames, directive, positive, negative)
            score += weight
            reference = name
            if frame["seconds"] is not None:
                millis = round(frame["seconds"] * 1000)
                reference += " at " + timestamp(frame["seconds"])
                bounds = window(row)
                if bounds:
                    reference += f" (served {timestamp(bounds[0])}–{timestamp(bounds[1])})"
            reference += ". " + _describe(frame, positive)
            if len(media_files(row)) > 1:
                cards = media_files(row)
                reference += f". Card {cards.index(name) + 1} of {len(cards)}"
                if "gallery" in directive.lower() and len(frames) > 1:
                    photos = [(path, f) for path, f in frames if path != cards[0]]
                    detail, closeup = max(photos, key=lambda pair: pair[1].get("colors", {}).get("dark red", 0)
                                          if pair[1].get("faces") else 0)
                    reference += f". Keep cover {cards[0]} and card {cards.index(detail)+1} ({detail}), "
                    reference += _describe(closeup, positive)

            if compare_copy or "caption" in directive.lower():
                reference += f". Caption “{copy}”"
            if directive and cta:
                reference += f". CTA “{cta}”"

    crop = re.search(r"top (\d+)%", directive)
    address = []
    if "address" in directive.lower() and frames:
        address = [line for line in frame["text"]
                   if re.search(r"\d{5,6}\b|\b(?:plot|road|street|avenue|block)\b", line, re.I)]
        if address:
            reference += ". Visible address “" + " / ".join(address) + "”"
            if not crop and row.get("region") and row["region"].lower() not in " ".join(address).lower():
                mismatch = f"Full artwork shows an address outside {row['region']}. A corrected render is required."
    if crop and frames:
        excluded = [line for line, y in zip(frame["text"], frame["textBottom"]) if 100 * y > int(crop[1])]
        if excluded and all(line in excluded for line in address):
            score = 1
            reference += f". Crop to the top {crop[1]}% to exclude “{' / '.join(excluded)}”"
        else:
            mismatch = "The crop could not be verified against the artwork."
    return {
        "source_id": name, "timestamp_ms": millis, "reference": reference, "reason": mismatch or directive,
        "allowed": not mismatch, "score": score,
    }


def prepare_creative(request, evidence, inspected):
    """Attach observations and apply the current placement clearance before planning."""
    generic, directives = requirements(request, evidence)
    observations = {}
    groups = defaultdict(list)
    media = defaultdict(list)
    approvals = {}
    for row in evidence["deliveries"] + evidence.get("peer_deliveries", []):
        key = row["delivery_id"]
        for name, frame in served_frames(row, inspected):
            if frame not in media[name]:
                media[name].append(frame)
        directive = directives.get((row["scope_id"], row["ad_id"]), generic) if row["eligible"] else ""
        observed = _observe(row, directive, request["question"], inspected, bool(generic))
        if row.get("ad_source") == "peer" and row["ad_copy"] and row["ad_copy"] not in observed["reference"]:
            observed["reference"] += f". Peer copy “{row['ad_copy']}”"
        observations[key] = observed
        if directive:
            groups[directive].append(observed)
            approvals[key] = observed
    for directive, candidates in groups.items():
        highest = max((x["score"] for x in candidates if x["allowed"]), default=0)
        for item in candidates:
            if item["allowed"] and (item["score"] < highest or highest <= 0):
                item["allowed"] = False
                item["reason"] = "No matching approval established. " + directive
    evidence["creative_observations"] = observations
    evidence["creative_eligibility"] = approvals
    evidence["media"] = dict(media)
