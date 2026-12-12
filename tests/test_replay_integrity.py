"""Coverage and replay keys are separate from per-request verdicts."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from main import replay_inputs
from reports import usage_report
from specialists import LocalStudio


class TraceIntegrity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "probe.jsonl"

    def write(self, rows):
        self.path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return self.path

    def test_replay_rejects_conflicts_in_both_orders(self):
        a = {"request": {"case_id": "one"}, "plan": {"case_id": "one"},
             "language_calls": [{"key": "same", "role": "review", "context": {"x": 1},
                                 "output": "KEEP", "mode": "local", "input_tokens": 12}],
             "evidence": {"media": {"example": [{"seconds": 0.5, "scene": {"score": 3.5}}]}}}
        b = deepcopy(a)
        b["request"]["case_id"] = b["plan"]["case_id"] = "two"
        b["language_calls"][0].update(mode="cached", input_tokens=0)
        for order in ([a, b], [b, a]):
            frames, studio = replay_inputs(self.write(order))
            self.assertEqual(studio.cache, {"same": "KEEP"})
            self.assertEqual(frames, a["evidence"]["media"])
        for change in ("prompt", "context", "frame"):
            bad = deepcopy(b)
            if change == "prompt":
                bad["language_calls"][0]["output"] = "REJECT"
                with self.assertRaises(ValueError):
                    LocalStudio([a, bad])
            elif change == "context":
                bad["language_calls"][0]["context"]["x"] = 2
            else:
                bad["evidence"]["media"]["example"][0]["scene"]["score"] = -3.5
            for order in ([a, bad], [bad, a]):
                with self.subTest(change=change, order=order[0]["request"]["case_id"]):
                    with self.assertRaisesRegex(ValueError, r"(?i)conflict.*(one.*two|two.*one)"):
                        replay_inputs(self.write(order))

    def test_usage_distinguishes_replay(self):
        sample = [{"language_calls": [], "evidence": {"media": {}}}]
        self.assertIn("Local inference", usage_report(sample, 10, False))
        replay = usage_report(sample, 10, True)
        self.assertNotIn("Local inference", replay)
        self.assertIn("recorded observations", replay)

    def test_full_coverage_is_default_and_subset_is_explicit(self):
        trace = Path(os.environ.get("SCORED_TRACES", ROOT / "runs/evaluation/scored_traces.jsonl"))
        if not trace.exists():
            self.skipTest("Set SCORED_TRACES to the current run")
        with trace.open(encoding="utf-8") as stream:
            rows = [json.loads(line) for line in stream]
        with (ROOT / "dataset/marketing_requests.csv").open(encoding="utf-8") as stream:
            ids = [r["case_id"] for r in csv.DictReader(stream)]
        self.assertEqual(ids, [r["request"]["case_id"] for r in rows])

        def audit(*args):
            return subprocess.run([sys.executable, "-B", "code/evaluation/main.py", str(self.path), *args],
                                  cwd=ROOT, text=True, capture_output=True)

        self.write(rows[1:])
        missing = audit()
        self.assertEqual(missing.returncode, 1)
        self.assertIn(ids[0], missing.stdout + missing.stderr)
        self.write(rows[:1])
        subset = audit("--subset")
        self.assertEqual(subset.returncode, 0, subset.stdout + subset.stderr)
        self.assertIn("subset", subset.stdout.lower())
        self.write([rows[0], rows[0]])
        self.assertEqual(audit("--subset").returncode, 1)
        bad = deepcopy(rows[0])
        bad["plan"]["case_id"] = ids[1]
        self.write([bad])
        self.assertEqual(audit("--subset").returncode, 1)
        bad["request"]["case_id"] = bad["plan"]["case_id"] = "case_nonexistent"
        self.write([bad])
        self.assertEqual(audit("--subset").returncode, 1)
