"""Check the source-backed placement gate, including the review's perception failures.

Run with a fresh scored_traces.jsonl path or set SCORED_TRACES for discovery.
No live inference or file mutations are needed.
"""

import json
import os
from copy import deepcopy
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from evaluation.clearance import verify_clearance
from evaluation.sources import AuditDataset
from main import plan
from placement import prepare_creative
from scenes import NEUTRAL, REVISION, observation_id, scene_query


class SceneRules(unittest.TestCase):
    def test_no_positive_score_without_corroboration(self):
        row = {"ad_id": "example", "brand": "Demo", "delivery_id": "example", "scope_id": "news",
               "ad_copy": "", "cta": "", "eligible": True, "media_path": "media/still.jpg"}
        rule = "The image shows a tilted lamp and open cabinet."
        limits = [{"scope_id": "news", "ad_id": "example", "reason": f"Partner placement sign-off. {rule}"}]
        evidence = {"deliveries": [row], "limits": limits}
        frame = {"seconds": None, "text": [], "labels": ["wood_processed"], "faces": 0}
        query = scene_query(rule, row["brand"])
        self.assertIn("tilted lamp", query)
        for score, background, expected in ((-1, -13, False), (2, 1, False), (2, -10, True)):
            with self.subTest(score=score, background=background):
                frame["scene"] = {"revision": REVISION, "observation": observation_id(row["media_path"], frame),
                                  "scores": {query: score, NEUTRAL: background}}
                prepare_creative({"question": "Which ad?"}, evidence, {row["media_path"]: [frame]})
                item = evidence["creative_eligibility"]["example"]
                self.assertEqual(item["allowed"], expected)
                self.assertEqual(item["status"], "cleared" if expected else "unverified")


class ReviewCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        configured = os.environ.get("SCORED_TRACES")
        path = Path(configured) if configured else ROOT / "runs/evaluation/scored_traces.jsonl"
        if not configured and not path.exists():
            raise unittest.SkipTest("Set SCORED_TRACES to the current run's scored_traces.jsonl")
        with path.open(encoding="utf-8") as handle:
            cls.cases = {r["request"]["case_id"]: r for r in map(json.loads, handle)
                         if r["evidence"].get("creative_eligibility")}
        if not configured and not any("scene" in f for r in cls.cases.values()
                                      for frames in r["evidence"]["media"].values() for f in frames):
            raise unittest.SkipTest("Set SCORED_TRACES to a run with recorded SigLIP observations")
        cls.audit = AuditDataset(ROOT / "dataset")

    def verified(self, record):
        q = record["request"]
        return verify_clearance(q, self.audit.case(q), record["evidence"], record["plan"])

    def assert_hold(self, record):
        # The original booking must fail audit on the changed evidence.
        self.assertFalse(self.verified(record))
        q, e = record["request"], record["evidence"]
        prepare_creative(q, e, e["media"])
        self.assertTrue(all(c["status"] == "unverified" for c in e["creative_eligibility"].values()))
        result = plan(q, e)
        self.assertEqual(result["allocations_json"], [])
        self.assertEqual(result["unallocated_budget_usd"], float(q["budget_usd"]))

    def test_controls(self):
        for case, record in self.cases.items():
            with self.subTest(case=case):
                self.assertTrue(self.verified(record))
        for case, ad, amount in ((71, "ad_200", 150), (192, "ad_201", 150), (409, "ad_212", 120)):
            record = self.cases[f"case_{case}"]
            self.assertEqual([(a["ad_variant_id"], a["allocation_usd"]) for a in
                              record["plan"]["allocations_json"]], [(ad, amount)])
        # A visual match cannot override a failed cancellation limit.
        self.assertEqual(self.cases["case_513"]["plan"]["unallocated_budget_usd"], 135)
        for case, ad in ((241, "ad_211"), (579, "ad_210")):
            e = self.cases[f"case_{case}"]["evidence"]
            self.assertEqual([r["ad_id"] for r in e["deliveries"]
                              if e["creative_eligibility"].get(r["delivery_id"], {}).get("allowed")], [ad])

    def test_missing_caption(self):
        record = deepcopy(self.cases["case_71"])
        for path, frames in record["evidence"]["media"].items():
            for frame in frames:
                if "scene" in frame and frame["seconds"] < 5:
                    frame["text"] = []
                    frame["textBottom"] = []
                    # Even a correctly bound high-scoring scene still needs the caption.
                    frame["scene"]["observation"] = observation_id(path, frame)
        self.assert_hold(record)

    def test_wood_is_not_a_dresser(self):
        record = deepcopy(self.cases["case_409"])
        e = record["evidence"]
        original, = [v["source_id"] for v in e["creative_eligibility"].values() if v["allowed"]]
        other, = [v["source_id"] for v in e["creative_eligibility"].values() if not v["allowed"]]
        e["media"][original] = deepcopy(e["media"][other])
        for frame in e["media"][original]:
            frame.update(text=[], textBottom=[])
            frame["labels"].append("wood_processed")
            frame["scene"]["observation"] = observation_id(original, frame)
        self.assert_hold(record)

    def test_low_scene_score_with_valid_metadata(self):
        record = deepcopy(self.cases["case_409"])
        for frames in record["evidence"]["media"].values():
            for frame in frames:
                if "scene" not in frame:
                    continue
                scores = frame["scene"]["scores"]
                scores.update({query: -1 for query in scores if query != NEUTRAL})
        self.assert_hold(record)

    def test_coordinated_clearance_and_booking_swap(self):
        record = deepcopy(self.cases["case_71"])
        for section in ("creative_eligibility", "creative_observations"):
            record["evidence"][section]["delivery_1979"].update(allowed=True, status="cleared")
        record["plan"]["allocations_json"][0]["ad_variant_id"] = "ad_201"
        self.assertFalse(self.verified(record))

    def test_location_risk_and_production_rights_are_case_specific(self):
        warning = self.cases["case_595"]["plan"]
        self.assertIn("SAMBHAJINAGAR", warning["rationale"])
        self.assertIn("SAMBHAJINAGAR", warning["creative_recommendations_json"][0]["reference"])
        self.assertIn("before release", warning["rationale"])
        self.assertNotIn("top 76%", warning["rationale"])
        self.assertIn("approved top 76%", self.cases["case_638"]["plan"]["rationale"])
        self.assertEqual(self.cases["case_639"]["plan"]["unallocated_budget_usd"], 150)

    def test_keep_approved_language_and_wording(self):
        for case in (388, 455):
            tests = self.cases[f"case_{case}"]["plan"]["comparisons_json"]
            proposal, = [t for t in tests if t["status"] == "proposed"]
            self.assertEqual(proposal["varied"], ["line break"])
            self.assertTrue({"language", "image", "approved wording"} <= set(proposal["held_fixed"]))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].endswith(".jsonl"):
        os.environ["SCORED_TRACES"] = sys.argv.pop(1)
    unittest.main()
