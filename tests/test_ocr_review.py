"""Verify that concise evidence preserves required cues and real addresses."""

from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from evaluation.clearance import _ocr_supported
from placement import _describe, prepare_creative


class OcrReview(unittest.TestCase):
    def test_issue_numbers_are_not_a_postal_address(self):
        frame = {"text": ["Highlights", "Resolved issues 20314, 38293, 63352"], "labels": ["document"]}
        summary = _describe(frame, {"highlight"})
        self.assertIn("Highlights", summary)
        self.assertNotIn("Address from OCR", summary)

    def test_required_section_must_survive_the_excerpt(self):
        directive = "Show the generated draft with its Highlights section visible."
        item = {"allowed": True, "reference": "On-screen text “Highlights”"}
        self.assertTrue(_ocr_supported(directive, item))
        item["reference"] = "On-screen text “Draft”. Caption “Highlights”"
        self.assertFalse(_ocr_supported(directive, item))
        item["reference"] = "Address from OCR “Resolved issues 20314, 38293, 63352”"
        self.assertFalse(_ocr_supported("", item))

    def test_citations_from_served_frames(self):
        path = Path(os.environ.get("SCORED_TRACES", ROOT / "runs/evaluation/scored_traces.jsonl"))
        if not path.exists():
            self.skipTest("Set SCORED_TRACES to the scored observations")
        stores = {52, 333, 452, 457, 515, 595, 638, 639}
        cues = {268: "Highlights", 627: "Highlights", 612: "for 4 lines",
                86: "Salted Caramel Creme", 397: "Salted Caramel Creme",
                138: "Postal Service", 426: "Postal Service", 513: "Matcha tea base"}
        targets = stores | cues.keys() | {642, 643}
        seen = set()
        with path.open(encoding="utf-8") as traces:
            for record in map(json.loads, traces):
                request, evidence = record["request"], record["evidence"]
                case = int(request["case_id"].split("_")[1])
                if case not in targets:
                    continue
                seen.add(case)
                raw = deepcopy(evidence["media"])
                prepare_creative(request, evidence, raw)
                self.assertEqual(raw, evidence["media"])
                references = " ".join(item["reference"] for item in evidence["creative_observations"].values())
                with self.subTest(case=case):
                    self.assertEqual("Address from OCR" in references, case in stores)
                    if case in stores:
                        self.assertIn("SAMBHAJINAGAR", references)
                    if case in cues:
                        self.assertIn(cues[case], references)
                    self.assertNotRegex(references, "paymeet|cuitoeners|tearamiou|teáramion|cranel|ecker")
        self.assertEqual(seen, targets)
