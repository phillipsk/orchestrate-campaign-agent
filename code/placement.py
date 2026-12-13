"""Check signed placement requirements using observed assets, copy and button text.

Track hard format restrictions separately from visual/text evidence. Only an
independent match to the current directive can clear an individual asset.
Neither filenames nor ad identifiers establish a visual match.
"""

from collections import defaultdict
import re

from scenes import NEUTRAL, actor_query, scene_query, scene_score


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
    """Descriptive tags can select a reference. They never authorize a booking."""
    content = " ".join(frame["text"] + frame["labels"]).replace("_", " ")
    return words(content) | {k for k, v in frame.get("colors", {}).items() if v >= .2}


def _copy_matches(directive, copy):
    """Check a named version against its own copy, including exclusions."""
    positive, negative = approval_clauses(directive)
    available = words(copy)
    if not copy or available & negative:
        return False
    # A separately named component is mandatory, even if the main wording
    # already passes the general overlap threshold.
    combined = re.fullmatch(r"(.+?) wording with (.+)", directive, re.I)
    if combined:
        return all(any(words(phrase) <= words(line) for line in copy.splitlines())
                   for phrase in combined.groups())
    # Require all words of a name or product and any model number. A hyphenated
    # first-step instruction may be expressed in several words in the copy.
    title = re.match(r"(?:[A-Z][\w]+(?:,? |$)){2,}(?:\d+)?", directive)
    if title:
        return words(title[0]) <= available and all(
            value in re.findall(r"\b\d+\b", copy) for value in re.findall(r"\b\d+\b", title[0])
        )
    step = re.search(r"first-([\w-]+)", directive, re.I)
    if step:
        return words(step[1].replace("-", " ")) <= available and "first" in copy.casefold()
    key = positive - words("visual text proof without walkthrough explainer availability get")
    if not key:
        return False
    if directive.lower().startswith("first ") and not re.search(r"\bfirst\b", copy, re.I):
        return False
    if "holiday" in available:
        available.add("festive")
    return len(key & available) >= min(len(key), max(3, (2 * len(key) + 2) // 3))


def _actor_context(path, frame, actor, frames):
    """Look for the named actor in the preceding second of the same served cut."""
    if frame["seconds"] is None or not frame.get("faces") or "people" not in frame["labels"]:
        return None
    for name, previous in reversed(frames):
        if name != path or previous["seconds"] is None or not 0 < frame["seconds"] - previous["seconds"] <= 1:
            continue
        score = scene_score(path, previous, actor)
        if (previous.get("faces") and "people" in previous["labels"] and score is not None
                and score - previous["scene"]["scores"][NEUTRAL] >= 4):
            return previous
    return None


def _scene_frame(directive, query, frames):
    """Require a strong direct match, or corroboration by a second sensor.

    The margins are screening heuristics in raw logit units.
    A large margin over generic ad imagery alone is never sufficient.
    """
    matches = []
    actor = actor_query(query)
    caption = re.search(r"with the ([\w-]+) caption", directive, re.I)
    for path, frame in frames:
        score = scene_score(path, frame, query)
        if score is None or score - frame["scene"]["scores"][NEUTRAL] < 4:
            continue
        faces, labels = frame.get("faces", 0), frame["labels"]
        text = " ".join(frame["text"])
        if caption and not words(caption[1]) <= words(text):
            continue
        if "facing" in query and (not faces or ("outdoor" in query and "outdoor" not in labels)):
            continue
        if "profile" in query and "people" not in labels:
            continue
        if "holding" in query and not faces:
            continue
        if actor and (score < 0 or not _actor_context(path, frame, actor, frames)):
            continue
        if "shared" in query and faces < 2:
            continue
        if "alone" in query and faces != 1:
            continue
        if "dark-red" in query and frame["colors"].get("dark red", 0) < .1:
            continue
        if "together" in query:
            subject = re.search(r"both (\w+)", query)
            if subject and text.casefold().count(subject[1]) < 2:
                continue
        # SigLIP can match packaging without a person. Count, activity and
        # clothing checks use Vision on that same frame, never a later scene.
        corroborated = (
            ("shared" in query or "alone" in query) and "tableware" in labels
            or "discussion" in query and faces and "clothing" in labels
            or "holding" in query and faces and "consumer_electronics" in labels
        )
        if score >= (-4 if corroborated else 0):
            # Among frames that already pass, cite a complete, legible caption.
            rank = (len(text.split()), -len(frame["text"])) if caption else (score,)
            matches.append((rank, path, frame))
    if matches:
        _, name, frame = max(matches, key=lambda x: x[0])
        return name, frame
    return None


def _screen_match(directive, frame):
    """Concrete requirements on legible text, prices, timing and color."""
    lower = directive.casefold()
    text = " ".join(frame["text"]).casefold()
    positive, _ = approval_clauses(directive)
    observed = words(text)
    quoted = list(re.finditer(r'(?:(no) )?[“"]([^”"]+)[”"]', lower))
    for quote in quoted:
        if (quote[2] in text) == bool(quote[1]):
            return False
    if any(not q[1] for q in quoted):
        return True
    if "price" in positive:
        if not re.search(r"[$£€₹]\s*\d+", text):
            return False
        if "monthly" in lower and not re.search(r"\bmo(?:nth(?:ly)?)?\b", text):
            return False
        units = re.search(r"\b(one|two|three|four|five|\d+)[ -](\w+) qualifier", lower)
        if units:
            qty = dict(one=1, two=2, three=3, four=4, five=5).get(units[1], units[1])
            return bool(re.search(rf"\b(?:{qty}|{units[1]}) {units[2]}s?\b", text))
    if "weekly" in positive:
        days = re.findall(r"\b(?:mon|tue|wed|thu|fri|sat|sun) \d+\b", text)
        return len(set(days)) >= 2 and bool(positive & observed)
    if "pdf" in positive:
        # The specific edition must be printed on the cover. A general
        # edition should show its subject and no excluded subtitle.
        topic = re.search(r"\b([\w-]+) pdf", lower)
        return bool(topic and words(topic[1]) <= observed)
    if positive & {"sku", "device"} and positive & {"white", "silver", "light", "dark", "black"}:
        shade = "light" if positive & {"white", "silver", "light"} else "dark"
        labels = set(frame["labels"])
        expected = {"consumer_electronics"} if "device" in positive else {"shoes", "footwear", "clothing"}
        return bool(labels & expected) and frame["colors"].get(shade, 0) >= .6
    if "purple" in positive and frame["colors"].get("purple", 0) < .2:
        return False
    if "presenter" in positive and not frame.get("faces"):
        return False
    if "headline" in positive:
        headline = re.search(r"written (.+?) headline", lower)
        return bool(headline and words(headline[1]) & observed)
    # Legible, literal spans from the directive take precedence over tags.
    label = re.search(r"\b(?:labeled|legible) (.+?)(?: wrapper|[.,]|$)", lower)
    if label:
        return label[1] in text
    if "search" in positive and "search" not in observed:
        return False
    return len(positive & observed) >= 2


def _gallery_detail(frames):
    """A color patch alone cannot establish that someone is holding the device."""
    return next(((path, f) for path, f in frames[1:]
                 if {"people", "consumer_electronics"} <= set(f["labels"])
                 and f["colors"].get("dark red", 0) >= .1), None)


def _witness(row, directive, frames, compare_copy):
    """Return the supporting frame(s), or no match. Never compare candidate scores."""
    lower = directive.casefold()
    copy = row.get("ad_copy") or ""
    if "body copy" in lower or "address" in lower:
        return frames  # Verified separately by language and crop/location checks.
    if compare_copy:
        return frames if _copy_matches(directive, copy) else []
    query = scene_query(directive, row["brand"])
    if query:
        match = _scene_frame(directive, query, frames)
        return [match] if match else []
    if "needs the caption" in lower:
        topic = lower.partition("needs the caption")[2].split(".")[0]
        return frames if "?" in copy and len(words(topic) & words(copy)) >= 2 else []
    if "gallery" in lower:
        cards = media_files(row)
        if len(frames) != len(cards) or any(name != card for (name, _), card in zip(frames, cards)):
            return []
        cover = frames[0][1]
        hues = [k for k, v in cover["colors"].items() if k not in ("dark", "light") and v >= .05]
        if not _screen_match(directive, cover) or len(hues) < 2 or not _gallery_detail(frames):
            return []
        return frames[:1]
    if "headline" in lower and "caption" in lower:
        caption = re.search(r"([\w-]+) caption", lower)
        if caption and not words(caption[1]) <= words(copy):
            return []
    matches = [(name, f) for name, f in frames if _screen_match(directive, f)]
    if re.search(r"\b(?:choice|selector)\b", lower):
        if not any(re.search(r"\b\d{1,2}:\d{2}", " ".join(f["text"])) for _, f in matches):
            return []
    return matches


def _format_mismatch(row, directive, frames):
    """Check explicit media, timing, language and destination constraints."""
    names = media_files(row)
    lower = directive.lower()
    copy = row.get("ad_copy") or ""
    if lower.endswith(" still") and not (len(names) == 1 and not names[0].lower().endswith(".mp4")):
        return "Still image required."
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
        # A localized introductory question or button cannot establish the
        # script of the offer. This is a script check, not a translation.
        offer = copy.split("?", 1)[-1]
        telugu = re.findall(r"[\u0c00-\u0c7f]+", offer)
        latin = re.findall(r"[a-zA-Z]+", offer)
        if "telugu body copy" in lower and (len(telugu) < 2 or len(latin) >= len(telugu)):
            return "The offer explanation needs Telugu body copy."
        if "english body copy" in lower and (telugu or len(latin) < 2):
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


def _heading_excerpt(text, best, positive):
    """Prefer complete headings to fragments when OCR also picked up fine print."""
    # A document heading immediately above a paragraph identifies the section
    # even on a blocked arm, where it may differ from the requested one.
    for i in range(1, len(text) - 1):
        if (text[i].isalpha() and text[i].istitle() and len(text[i+1]) >= 75
                and len(text[i-1]) < 75 and any(c.isdigit() for c in text[i-1])):
            return [i-1, i]
    if (len(text) > 2 and text[2].islower() and not words(text[2]) & positive
            and all(line and line[0].isalpha() and (line.istitle() or line.isupper())
                    and words(line) for line in text[:2])):
        return [i for i in best if i < 2 or (text[i].istitle() and words(text[i]) & positive)]

    matched = [i for i in best if words(text[i]) & positive]
    if len(matched) >= 3:
        # Multiple mentions of the same cue often include noisy prefixes.
        terms = set().union(*(words(text[i]) & positive for i in matched))
        if len(terms) == 1:
            return [i for i in matched if words(text[i].split()[0]) & positive] or best
        if len(matched) == len(best):
            return [i for i in matched if text[i].isalpha() and text[i].istitle()] or best
    return best


def _describe(frame, positive, *, extra_content=False):
    text = frame["text"]
    # Show the lines most closely tied to the request, in their reading order.
    def priority(i):
        line = text[i]
        if extra_content:
            # In the tail of an overlong cut, surface the recurring UI
            # terms and any displayed choices over incidental slogans.
            if re.search(r"\d+:\d+", line):
                return 3
            return sum(bool(words(line) & words(other)) for other in text if other != line)
        if "price" in positive and re.search(r"[$£€₹]|\bmo(?:nth(?:ly)?)?\b|\d+ lines?\b", line, re.I):
            return 2
        if "weekly" in positive and re.search(r"\b(?:mon|tue|wed|thu|fri|sat|sun) \d+\b", line, re.I):
            return 2
        return len(words(line) & positive)

    limit = 5 if "price" in positive else 4
    best = sorted(range(len(text)), key=lambda i: -priority(i))[:limit]
    if "weekly" in positive:
        best = best[:2] + [i for i in range(len(text)) if words(text[i]) & positive][:2]
        best += [i for i in range(len(text)) if re.search(r"\d+[ap]?-\d+[ap]", text[i])][:1]
        best = set(best)
    # In local-store artwork the postal line is more useful than an
    # incidental slogan. Keep the rest of the raw OCR in the trace.
    # Require a locality before the postal code. Lists of issue numbers on
    # software screens can contain commas and five-digit numbers too.
    postal = [i for i, line in enumerate(text) if line.count(",") >= 2
              and re.search(r",\s*[^\W\d_][^\d,]*[ -]\s*\d{5,6}\s*$", line)]
    if postal:
        best = set(postal + [i for i, line in enumerate(text)
                             if re.search(r"\b(?:plot|road|street|avenue|block)\b", line, re.I)])
    elif not extra_content and "weekly" not in positive and not any(re.search(r"[$£€₹]", text[i]) for i in best):
        best = _heading_excerpt(text, best, positive)
    fragments = [text[i][:90] for i in sorted(best)]
    detail = []
    if fragments:
        detail.append(("Address from OCR “" if postal else "On-screen text “") + " / ".join(fragments) + "”")
    if frame["labels"]:
        detail.append("visual tags " + ", ".join(frame["labels"][:6]).replace("_", " "))
    if frame.get("faces"):
        detail.append(f"detected faces {frame['faces']}")
    colors = [(key, value) for key, value in sorted(frame.get("colors", {}).items()) if value >= .1]
    if colors:
        detail.append("central color coverage " + ", ".join(f"{k} {v:.0%}" for k, v in colors))
    return ". ".join(detail)


def _contrast(row, directive, negative, frames):
    """Illustrate a blocked arm after deciding clearance. Never authorize it here."""
    duration = re.search(r"maximum (\d+(?:\.\d+)?)[ -]second", directive, re.I)
    if duration and window(row):
        end = window(row)[0] + float(duration[1])
        extra = [(path, f) for path, f in frames if f["seconds"] is not None and f["seconds"] >= end]
        if extra:
            return max(extra, key=lambda pair: len(pair[1]["text"])), "Outside the permitted duration"
    # The asset may have a second recorded scene description matching an
    # explicit exclusion, e.g. a shared table instead of a solo shot.
    queries = {q for _, f in frames for q in f.get("scene", {}).get("scores", {})
               if q != NEUTRAL and words(q) & negative}
    for query in sorted(queries):
        matched = _scene_frame(query, query, frames)
        if matched:
            return matched, f"Contrasting scene matched by the model “{query.rstrip('.')}”"
    return None, ""


def _best_frame(frames, positive, negative):
    """Prefer a legible match in the served cut over incidental fine print."""

    def relevance(pair):
        frame = pair[1]
        tags = _visual_terms(frame)
        overlap = len(positive & tags) - len(negative & tags)
        # Avoid treating a blue sky as evidence of a blue product.
        color = sum(p for key, p in frame.get("colors", {}).items()
                    if key in positive and key + "_sky" not in frame["labels"])
        headline = max((len(words(line) & positive) / max(1, len(words(line)))
                        for line in frame["text"]), default=0)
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
            reference = reference.rstrip(".") + f". Audience language setting {row['language']}. CTA “{cta}”."

    if "caption-only" in directive.lower() and not frames and copy:
        score = 1
    verified = True
    if directive and not frames and "body copy" not in directive.lower():
        if "caption-only" in directive.lower():
            phrase = re.search(r"show the (.+?) promise", directive, re.I)
            verified = bool(copy and phrase and words(phrase[1]) <= words(copy))
        else:
            verified = not media_files(row) and _copy_matches(directive, copy)
    millis = None
    if frames and "body copy" not in directive.lower():
        if re.search(r"(?:opening|first) second\b|opening shot", directive, re.I):
            start = (window(row) or (0,))[0]
            frames = [(path, f) for path, f in frames if f["seconds"] is None or f["seconds"] < start + 1]
            if not frames:
                mismatch = "Opening second unavailable."
        if frames:
            matches = _witness(row, directive, frames, compare_copy) if directive and not mismatch else frames
            verified = bool(matches)
            contrast, note = _contrast(row, directive, negative, frames) if mismatch or not verified else (None, "")
            name, frame, weight = _best_frame([contrast] if contrast else matches or frames, positive, negative)
            score += weight
            reference = name
            if frame["seconds"] is not None:
                millis = round(frame["seconds"] * 1000)
                reference += " at " + timestamp(frame["seconds"])
                bounds = window(row)
                if bounds:
                    reference += f" (served {timestamp(bounds[0])}–{timestamp(bounds[1])})"
            gallery = verified and not mismatch and "gallery" in directive.lower()
            if gallery:
                title = next((line for line in frame["text"] if words(line) & positive), "")
                hues = [k for k, v in sorted(frame["colors"].items()) if k not in ("dark", "light") and v >= .05]
                reference += f". Cover “{title}”, colors include " + ", ".join(hues)
            else:
                reference += ". " + _describe(frame, positive, extra_content=bool(contrast and mismatch))
                if note:
                    reference += ". " + note
            query = scene_query(directive, row["brand"]) if directive else ""
            if query and verified and not mismatch:
                reference += f". The scene model matched “{query.rstrip('.')}”"
                actor = actor_query(query)
                if actor:
                    context = _actor_context(name, frame, actor, frames)
                    reference += f". Actor context “{actor.rstrip('.')}” at {timestamp(context['seconds'])}"
            if verified and not mismatch and re.search(r"\b(?:choice|selector)\b", directive, re.I):
                selector = next((f for _, f in matches if re.search(r"\b\d{1,2}:\d{2}", " ".join(f["text"]))), None)
                if selector and selector["seconds"] is not None:
                    times = " / ".join(line for line in selector["text"] if re.search(r"\d+:\d+", line))
                    reference += f". Time choices at {timestamp(selector['seconds'])} include “{times}”"
            if len(media_files(row)) > 1:
                cards = media_files(row)
                reference += f". Card {cards.index(name) + 1} of {len(cards)}"
                if gallery:
                    detail, closeup = _gallery_detail(frames)
                    reference += f". Keep card {cards.index(detail)+1} ({detail}), "
                    reference += f"people and device tags, dark red {closeup['colors']['dark red']:.0%}"

            if compare_copy or "caption" in directive.lower():
                reference += f". Caption “{copy}”"
            if directive and cta:
                reference += f". CTA “{cta}”"

    crop = re.search(r"top (\d+)%", directive)
    address = []
    if "address" in directive.lower() and frames:
        address = [line for line in frame["text"]
                   if re.search(r"\d{5,6}\b|\b(?:plot|road|street|avenue|block)\b", line, re.I)]
        if not address:
            verified = False
        if address:
            if " / ".join(address) not in reference:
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
    if mismatch and "could not be verified" not in mismatch and "unavailable" not in mismatch:
        status = "excluded"
    elif not verified or mismatch:
        status = "unverified"
        mismatch = mismatch or "Required cue not verified. " + directive
    else:
        status = "cleared"
    return {
        "source_id": name, "timestamp_ms": millis, "reference": reference, "reason": mismatch or directive,
        "allowed": status == "cleared", "score": score, "status": status,
    }


def prepare_creative(request, evidence, inspected):
    """Attach observations and apply the current placement clearance before planning."""
    generic, directives = requirements(request, evidence)
    observations = {}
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
            approvals[key] = observed
    evidence["creative_observations"] = observations
    evidence["creative_eligibility"] = approvals
    evidence["media"] = dict(media)
