"""Ground placement approvals, creative suggestions and peer comparisons in local assets."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import subprocess
import tempfile

from comparisons import cite
from design import best_base, test_requested
from placement import media_files, prepare_creative, served_frames, timestamp


def frames_for_delivery(row):
    segments = row.get("segments", [])
    if not segments:
        return {0, 500, 1000, 3000, 5000, 7500, 9500}
    stamps = set()
    first = min(item["segment_start_ms"] for item in segments)
    for segment in segments:
        start, end = segment["segment_start_ms"], segment["segment_end_ms"]
        if end > start:
            stamps.add((start + end) // 2)
            if start == first:
                stamps.add(start + min((end - start) // 4, 250))
            # Capture the transition after the opening second on the
            # delivery's own timeline, even if no other cut uses the master.
            if start <= first + 1000 < end:
                stamps.add(first + 1000)
    return stamps


def _extract(job):
    media, millis, frame = job
    subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{millis / 1000:.3f}",
         "-i", str(media), "-vf", "scale=iw*2:ih*2:flags=lanczos", "-frames:v", "1", str(frame)],
        check=True,
    )


def inspect_media(dataset, media_paths, pairs=()):
    """Run local models once for each still and unique requested timestamp."""
    filenames = {name.strip() for path in media_paths for name in path.splitlines() if name.strip()}
    selected = defaultdict(set)
    for _, evidence in pairs:
        for row in evidence["deliveries"] + evidence.get("peer_deliveries", []):
            for name in media_files(row):
                filenames.add(name)
                if name.lower().endswith(".mp4"):
                    selected[name].update(frames_for_delivery(row))
    results = defaultdict(list)
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        inspector = scratch / "inspect-media"
        subprocess.run(
            ["swiftc", str(Path(__file__).with_name("inspect_media.swift")), "-o", str(inspector)],
            check=True,
        )
        frames = {}
        media_root = (dataset / "media").resolve()
        jobs = []
        for index, name in enumerate(sorted(filenames)):
            media = (dataset / name).resolve()
            if not media.is_relative_to(media_root) or not media.is_file():
                raise ValueError(f"Expected a local creative in the supplied media directory: {name}")
            if media.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                frames[str(media)] = (name, None)
            elif media.suffix.lower() == ".mp4":
                for millis in sorted(selected[name] or frames_for_delivery({})):
                    output = scratch / f"{index}-{millis}.png"
                    jobs.append((media, millis, output))
                    frames[str(output)] = (name, millis / 1000)
        with ThreadPoolExecutor(max_workers=4) as workers:
            list(workers.map(_extract, jobs))
        # Some short videos end before the default sampling horizon.
        existing = [path for path in frames if Path(path).is_file()]
        if existing:
            inspected = json.loads(subprocess.check_output([str(inspector), *existing]))
            for frame, data in inspected.items():
                name, stamp = frames[frame]
                results[name].append({"seconds": stamp, **data})
            from scenes import observe_scenes
            observe_scenes(results, frames, pairs)
    for observations in results.values():
        observations.sort(key=lambda row: row["seconds"] if row["seconds"] is not None else -1)
    return dict(results)


def _segment_edit(row, observed, inspected, refs):
    """Use observed clicks per playback to prioritize an edit, never to justify spend."""
    segments = sorted((s for s in row.get("segments", [])
                       if s["playbacks_at_start"] and s["cta_clicks"] is not None),
                      key=lambda item: item["segment_start_ms"])
    if len(segments) < 2:
        return None

    def rate(s):
        return 100 * s["cta_clicks"] / s["playbacks_at_start"]

    later = max(segments[1:], key=rate)
    choices = [(name, frame) for name, frame in served_frames(row, inspected)
               if frame["seconds"] is not None and
               later["segment_start_ms"] <= round(frame["seconds"] * 1000) < later["segment_end_ms"]]
    if not choices:
        return None
    name, frame = max(choices, key=lambda item: len(item[1]["text"]))
    stamp = timestamp(frame["seconds"])
    detail = " / ".join(frame["text"][:8] or frame["labels"][:4])
    if not detail:
        return None
    findings = []
    for segment in (segments[0], later):
        start, end = segment["segment_start_ms"] / 1000, segment["segment_end_ms"] / 1000
        finding = (f"{start:g}–{end:g}s had {segment['cta_clicks']} CTA clicks from "
                   f"{segment['playbacks_at_start']} starts ({rate(segment):.2f} per 100)")
        refs.append({"source_id": segment["segment_report_id"], "detail": finding})
        findings.append(finding)
    observed.update(source_id=name, timestamp_ms=round(frame["seconds"] * 1000),
                    reference=f"{name} at {stamp}. {detail}. " + ". ".join(findings) + ".")
    return "opening shot", f"Test the scene at {stamp} as the opening. Judge the edit on settled client outcomes."


def _edit(question, row, observed, gated):
    directive = observed["reason"]
    copy = row["ad_copy"] or ""
    if gated:
        if not observed["allowed"]:
            return "placement approval", "Hold the supplied creative. " + directive
        if "top " in directive and "%" in directive:
            crop = re.search(r"top (\d+)%", directive)
            if crop:
                return "artwork crop", (f"Use only the top {crop[1]}% to remove the conflicting store address. "
                                        "Preserve the supplied local caption and CTA.")
        return "approved placement", "Retain the matching placement features. " + directive
    if re.search(r"opening[ -](?:shot|scene|visual)", question) and observed["timestamp_ms"]:
        stamp = timestamp(observed["timestamp_ms"] / 1000)
        return "opening shot", f"Test moving the moment at {stamp} to the opening."
    if copy:
        # Contrast the same action in question and statement form without changing eligibility.
        line = re.split(r"(?<=[.?!])\s+|\n", copy.strip(), maxsplit=1)[0]
        form = "a direct statement" if line.endswith("?") else "a question"
        return "opening copy", f"Rephrase the first line “{line}” as {form}. Preserve the same meaning and conditions."
    return "layout", "Test a closer view of the featured subject while preserving the approved offer."


def _peer_hypothesis(peer, row, inspected):
    """Quote a distinctive peer cue and vary only the way the client's offer is presented."""
    copy = peer["ad_copy"] or ""
    client = row["brand"]
    headlines = [" ".join(frame["text"]) for _, frame in served_frames(peer, inspected)]
    control = [row["ad_copy"] or "", *(" ".join(f["text"]) for _, f in served_frames(row, inspected))]
    original = " ".join(control).casefold()
    # Prefer a visible cue. Each rule specifies the evidence needed for its treatment.
    options = (
        (r"(?:shipped|delivered) [^.!?]{0,35}\b(?:door|home|doorstep)\b", "fulfillment explanation",
         "Open with what happens after confirmation. Preserve the existing fulfillment conditions.",
         "Explain the next step without promising home delivery."),
        (r"(?:valid (?:at|in) )?(?:participating|selected) (?:stores|retailers|locations)[^.]*", "availability wording",
         f"Put the existing {client} availability condition in the opening line. Keep its scope unchanged.",
         "Surface the client's own availability condition without importing a store promotion."),
        (r"free delivery", "delivery message",
         "Lead with a request to check local delivery eligibility. Keep all current offer terms.",
         "Separate delivery from the peer's other incentives and avoid promising a waiver."),
        (r"\b(?:clear\w*|quality) (?:calls|[^.]{1,40}for calls)\b", "product demonstration",
         "Open on the existing product in use during a call. Keep all product claims unchanged.",
         "Demonstrate a use case without borrowing an endorsement or a superiority claim."),
        (r"\b(?:clock in|start (?:work|your shift)|workday)\b(?:, \w+ \w+)?", "workday framing",
         "Show the same product at the start of a work shift. Retain the current model and booking terms.",
         "Place the product in a work routine without transferring incentives."),
        (r"(?:easy to |quick to )?set up.{0,12}ready to \w+", "headline structure",
         "Break the existing headline into two short clauses covering the first action and the intended result.",
         "Connect setup to the payoff using the client's own wording."),
        (r"holiday \w+|when you give [^,]+", "occasion framing",
         "Lead with the gift occasion in the headline, retaining the product and conditions.",
         "Frame the purchase around the recipient."),
        (r"\b(?:morning|breakfast) \w+", "occasion framing",
         "Frame the existing pickup as a morning routine in the first line. Keep the same menu and terms.",
         "Borrow a time-of-day cue without importing the bundle."),
        (r"\b(?:double|triple|two|three) \w+ \w+", "product framing",
         f"Group the existing {client} choices in one view. Keep the same flavors and offer.",
         "Use the range of choices as the focal point."),
        (r"\b(?:now|you're|it) (?:glow|shine|light)\w*(?: with \w+)?", "on-screen emphasis",
         "Increase contrast on the existing feature label against its background.",
         "Make the feature easier to notice with a single visual treatment."),
    )
    for pattern, element, change, reason in options:
        for text in [*headlines, copy]:
            matched = re.search(pattern, text, re.I)
            if matched and matched[0].casefold() not in original:
                quote = matched[0].strip()
                return element, change, f"{peer['brand']} uses “{quote}”. {reason}", quote
    return None


def propose_creative(request, evidence, result, inspected):
    """Pick a grounded creative reference even when today's rollout is on hold."""
    question = request["question"]
    approved = evidence["creative_eligibility"]
    # Separate a signed crop/lock from an apparent location conflict in a
    # caption-led brief. A booking recommendation never grants production rights.
    funded = {(a["scope"]["scope_id"], a["ad_variant_id"]) for a in result["allocations_json"]}
    warnings = {}
    for client in evidence["deliveries"]:
        if (client["scope_id"], client["ad_id"]) not in funded:
            continue
        region = client["region"]
        if not region or region.casefold() not in (client["ad_copy"] or "").casefold():
            continue
        if "address" in approved.get(client["delivery_id"], {}).get("reason", "").casefold():
            continue
        for path, frame in served_frames(client, inspected):
            address = next((line for line in frame["text"]
                            if line.count(",") >= 2 and re.search(r"\b\d{5,6}\b", line)), None)
            if not address or region.casefold() in " ".join(frame["text"]).casefold():
                continue
            note = (f"The {region} caption needs a location check. The image reads “{address}”. "
                    "Confirm the address with the local team before release. No crop is assumed.")
            warnings[client["delivery_id"]] = note
            result["rationale"] += " " + note
            cite(result, path, note)
            break
    trial = test_requested(request, evidence, result)
    repeat = "apply the proposed creative edit" in question.lower()
    if not (approved or trial or repeat):
        return
    row = best_base(request, evidence, result) if trial else None
    observations = evidence["creative_observations"]
    if not row:
        candidates = [d for d in evidence["deliveries"] if d["eligible"]]
        if not candidates:
            return
        row = max(candidates, key=lambda d: (
            (d["scope_id"], d["ad_id"]) in funded,
            observations[d["delivery_id"]]["allowed"],
            d["delivery_id"] in approved,
            observations[d["delivery_id"]]["score"],
        ))
    observed = observations[row["delivery_id"]].copy()
    refs = result["evidence_refs_json"]
    edit = None
    if row.get("segments") and re.search(r"per 100|segment report|opening-shot", question, re.I):
        edit = _segment_edit(row, observed, inspected, refs)
    if not edit:
        edit = _edit(question.lower(), row, observed, row["delivery_id"] in approved)
    if repeat:
        action = "Keep the funded version" if result["allocations_json"] else "Defer rollout"
        edit = "tested creative", f"{action} under the measured comparison and current booking limits."
    if row["ad_copy"] and row["delivery_id"] not in approved and (
        repeat or re.search(r"testable sentence|verification.message|verification instruction|opening[ -]line|"
                            r"sentence about verification|first line|opening.copy|text.only|delivery.message",
                            question, re.I)
    ):
        observed.update(source_id=row["ad_id"], timestamp_ms=None, reference=row["ad_copy"])
    if not observed["reference"]:
        return
    if row["delivery_id"] in approved:
        reason = ("Matches the current creative restriction." if observed["allowed"]
                  else "The supplied placement lacks verified clearance.")
    elif edit[0] == "opening shot":
        reason = "Playback evidence identifies a moment to test. Only settled qualifying outcomes justify a switch."
    else:
        goal = request["success_event"].replace("_", " ")
        reason = f"Use the existing {row['brand']} execution as the control and measure {goal}."
    recommendation = {
        "ad_variant_id": row["ad_id"], "delivery_id": row["delivery_id"],
        "source_id": observed["source_id"], "reason": reason,
        "element": edit[0], "proposed_change": edit[1], "reference": observed["reference"],
    }
    if row["delivery_id"] in warnings:
        recommendation["reason"] = warnings[row["delivery_id"]]
    if observed["timestamp_ms"] is not None:
        recommendation["timestamp_ms"] = observed["timestamp_ms"]
    result["creative_recommendations_json"].append(recommendation)
    cite(result, observed["source_id"], observed["reference"])
    if evidence.get("peer_deliveries") and "peer" in question.lower():
        peers = evidence["peer_deliveries"]
        named = set(re.findall(r"\bdelivery_\d+\b", question))
        peer = next((d for d in peers if d["delivery_id"] in named), peers[0])
        clue = observations[peer["delivery_id"]]
        if clue["reference"]:
            recommendation["peer_reference"] = clue["reference"]
            idea = _peer_hypothesis(peer, row, inspected)
            if idea:
                element, change, inspiration, quote = idea
                recommendation.update(element=element, proposed_change=change, peer_inspiration=inspiration,
                                      peer_quote=quote, peer_delivery_id=peer["delivery_id"], reason=inspiration)
                cite(result, peer["delivery_id"], inspiration)
            cite(result, clue["source_id"], clue["reference"])
            if peer["ad_copy"]:
                cite(result, peer["ad_id"], f"{peer['brand']} copy “{peer['ad_copy']}”")
