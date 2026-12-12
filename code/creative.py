"""Read creative files and extract timestamped text and image labels with Apple Vision."""

import json
import re
from datetime import date, timedelta
from decimal import Decimal
import subprocess
import tempfile
from pathlib import Path


def inspect_media(dataset, media_paths):
    results = {}
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        inspector = scratch / "inspect-media"
        subprocess.run(
            ["swiftc", str(Path(__file__).with_name("inspect_media.swift")), "-o", str(inspector)],
            check=True,
        )
        frames = {}
        media_root = (dataset / "media").resolve()
        for index, name in enumerate(sorted(set(media_paths) - {""})):
            media = (dataset / name).resolve()
            if not media.is_relative_to(media_root) or not media.is_file():
                continue
            if media.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                frames[str(media)] = (name, None)
                continue
            if media.suffix.lower() == ".mp4":
                for stamp in (0, 1, 3, 5):
                    output = scratch / f"{index}-{stamp}.jpg"
                    subprocess.run(
                        ["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", str(stamp),
                         "-i", str(media), "-frames:v", "1", str(output)],
                        check=True,
                    )
                    if output.is_file():
                        frames[str(output)] = (name, stamp)
        if frames:
            inspected = json.loads(subprocess.check_output([str(inspector), *frames]))
            for frame, data in inspected.items():
                name, stamp = frames[frame]
                results.setdefault(name, []).append({"seconds": stamp, **data})
    for observations in results.values():
        observations.sort(key=lambda row: row["seconds"] if row["seconds"] is not None else -1)
    return results


def propose_creative(request, evidence, result, inspected):
    """Suggest a controlled creative test from observed evidence when requested."""
    question = request["question"].lower()
    if not any(word in question for word in ("test", "creative", "edit", "opening", "headline", "image", "video")):
        return
    assigned = {(entry["scope"]["scope_id"], entry["ad_variant_id"]) for entry in result["allocations_json"]}
    candidates = [row for row in evidence["deliveries"] if (row["scope_id"], row["ad_id"]) in assigned]
    candidates.sort(key=lambda row: not bool(inspected.get(row["media_path"])))
    if not candidates:
        return
    ad = candidates[0]
    media_path = ad["media_path"]
    observations = inspected.get(media_path, [])
    later_frame = next((frame for frame in observations if frame["seconds"] and frame["text"]), None)
    if later_frame:
        stamp = later_frame["seconds"]
        text = " / ".join(later_frame["text"][:2])
        reference = f"{media_path} at 00:{stamp:02d}. Visible text: {text}"
        change = f"Test opening with the scene from 00:{stamp:02d}."
        element = "opening scene"
        source = media_path
    elif observations and (observations[0]["text"] or observations[0]["labels"]):
        frame = observations[0]
        detail = " / ".join(frame["text"][:2]) if frame["text"] else ", ".join(frame["labels"])
        timestamp = f" at 00:{frame['seconds']:02d}" if frame["seconds"] is not None else ""
        reference = f"{media_path}{timestamp}. Model observation: {detail}"
        change = "Test making the existing call to action more prominent in the creative."
        element = "call-to-action prominence"
        source = media_path
    elif ad["ad_copy"]:
        reference = ad["ad_copy"]
        change = "Test moving the existing call to action to the first line of the copy."
        element = "call-to-action placement in copy"
        source = ad["ad_id"]
    else:
        return
    result["creative_recommendations_json"].append({
        "ad_variant_id": ad["ad_id"], "element": element, "proposed_change": change, "reference": reference,
    })
    result["evidence_refs_json"].append({"source_id": source, "detail": reference})
    if not any(term in question for term in ("test", "experiment", "compare")):
        return
    comparison = {
        "status": "proposed",
        "comparison_id": None,
        "arms": ["current creative", "edit to " + element],
        "varied": [element],
        "held_fixed": ["audience", "placement", "offer", "budget per arm", "reporting window"],
        "available_for_test_usd": result["unallocated_budget_usd"],
        "decision_rule": (
            f"Consider switching after both arms settle if {request['objective']} improves "
            f"and {request['secondary_metric']} stays {request['secondary_operator']} "
            f"{request['secondary_limit_pct']}%."
        ),
    }
    text = request["question"]
    arm_price = re.search(r"\$(\d+(?:\.\d+)?) (?:of media )?per arm", text, re.IGNORECASE)
    fee = re.search(r"one-time \$(\d+(?:\.\d+)?) (?:setup )?fee", text, re.IGNORECASE)
    if arm_price:
        cost = Decimal(arm_price[1]) * 2 + (Decimal(fee[1]) if fee else 0)
        comparison["estimated_cost_usd"] = float(cost)
        comparison["fits_budget"] = cost <= Decimal(str(result["unallocated_budget_usd"]))
    days = re.search(r"(\d+)[ -]day(?:s)? (?:of )?delivery.*?(\d+)[ -]day(?:s)? (?:of )?(?:reporting|settlement)", text, re.IGNORECASE)
    review = re.search(r"(?:review|result)[^.]*?by (\d{4}-\d{2}-\d{2})", text, re.IGNORECASE)
    if review:
        comparison["fits_deadline"] = (
            date.fromisoformat(request["as_of"]) + timedelta(days=int(days[1]) + int(days[2]))
            <= date.fromisoformat(review[1])
            if days else None
        )
    result["comparisons_json"].append(comparison)
