"""Whole-run checks that cannot be established by inspecting isolated plans."""

from collections import Counter, defaultdict


def require_coverage(records, expected, *, subset=False):
    """A scored replay can be reordered, but each source request must occur exactly once."""
    ids = Counter(row["request"]["case_id"] for row in records)
    errors = []
    if not ids:
        errors.append("empty run")
    missing = set(expected) - ids.keys()
    unexpected = ids.keys() - set(expected)
    repeated = {case for case, n in ids.items() if n > 1}
    mismatch = {row["request"]["case_id"] for row in records
                if row["request"]["case_id"] != row["plan"]["case_id"]}
    for label, cases in (("missing", set() if subset else missing), ("unexpected", unexpected),
                         ("duplicate", repeated), ("request/plan mismatch", mismatch)):
        if cases:
            errors.append(f"{label} ({len(cases)}): {', '.join(sorted(cases)[:10])}")
    if errors:
        raise ValueError("Request coverage failed. " + ". ".join(errors))


def _unique(items, kind):
    """Equal repeated observations are common. Never let trace order resolve a conflict."""
    index = {}
    for case, key, value in items:
        origin, prior = index.setdefault(key, (case, value))
        if prior != value:
            raise ValueError(f"Conflicting {kind} {key!r} in {origin} and {case}")
    return {key: value for key, (_, value) in index.items()}


def replay_responses(records):
    # Live and cached uses legitimately have different token counts and execution modes.
    calls = _unique(((row["request"]["case_id"], call["key"],
                      (call["role"], call["context"], call["output"]))
                     for row in records for call in row["language_calls"]), "prompt")
    return {key: payload[2] for key, payload in calls.items()}


def replay_media(records):
    frames = _unique(((row["request"]["case_id"], (name, frame["seconds"]), frame)
                      for row in records for name, observations in row["evidence"]["media"].items()
                      for frame in observations), "frame")
    media = defaultdict(list)
    for (name, _), frame in frames.items():
        media[name].append(frame)
    for observations in media.values():
        observations.sort(key=lambda f: -1 if f["seconds"] is None else f["seconds"])
    return dict(media)


def verify_shared_inputs(records):
    replay_responses(records)
    replay_media(records)
    _unique(((row["request"]["case_id"], frame["scene"]["batch"], frame["scene"]["tokens"])
             for row in records for frames in row["evidence"]["media"].values()
             for frame in frames if "scene" in frame), "scene batch usage")
