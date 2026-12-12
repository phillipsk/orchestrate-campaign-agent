"""Test the actual customer-facing difference, not just the presence of two labels."""

import json
import os
import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from evaluation.content import creative_terms
from evaluation.main import AuditDataset
from main import analyze, load_pairs
from specialists import LocalStudio


class DraftReview(unittest.TestCase):
    def test_extracted_copy_closes_at_the_actual_quotation(self):
        studio = LocalStudio([])
        studio.ask = lambda *args: "Same phones proposition visible"
        self.assertEqual(studio.visible_cue("Require the “Same phones” proposition visible.", [{}]),
                         "Same phones")
        studio.ask = lambda *args: "blue running shoes"
        self.assertEqual(studio.visible_cue("Require blue running shoes.", [{}]), "blue running shoes")

    def test_unsupported_product_facts_do_not_reach_the_reviewer(self):
        studio = LocalStudio([])
        context = {"current_copy": "Check your current device.", "current_evidence": "Silver finish"}
        for draft in ("Highlighting the phone may draw attention to a popular, eligible model.",
                      "Showing the eligible silver models may help owners make a choice.",
                      "Stronger contrast could draw attention to the best-selling device.",
                      "This phone will always guarantee a cheaper offer."):
            with self.subTest(draft=draft):
                replies = iter([draft])
                studio.ask = lambda *args: next(replies)
                self.assertIsNone(studio.draft(context, []))
        valid = "Higher contrast may help shoppers notice the trade-in prompt and check their current device."
        for verdict, expected in (("KEEP supported", valid), ("REJECT premise", None)):
            replies = iter([valid, verdict])
            studio.ask = lambda *args: next(replies)
            self.assertEqual(studio.draft(context, []), expected)


class ProposalReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = AuditDataset(ROOT / "dataset")
        cls.rows = {int(q["case_id"][5:]): (q, e) for q, e in load_pairs(ROOT / "dataset", True, None)}
        cls.media = {}
        path = Path(os.environ.get("SCORED_TRACES", ROOT / "runs/evaluation/scored_traces.jsonl"))
        if path.exists():
            with path.open(encoding="utf-8") as f:
                cls.media = {int(r["request"]["case_id"][5:]): r["evidence"]["media"]
                             for r in map(json.loads, f)}

    def proposal(self, num, vision=False):
        if vision and num not in self.media:
            self.skipTest("Set SCORED_TRACES to the current run")
        q, e = deepcopy(self.rows[num])
        plan = analyze(q, e, self.media.get(num, {}), None, self.audit)["plan"]
        trial, = [t for t in plan["comparisons_json"] if t["status"] == "proposed"]
        self.assertTrue(creative_terms(q, e, plan))
        return q, e, plan, trial

    def test_product_question_and_campaign_event_stay_separate(self):
        for n, affordable in [(446, True), (122, False)]:
            q, e, plan, trial = self.proposal(n)
            self.assertIn("featured tiramisu drink", trial["decision_rule"])
            self.assertEqual(trial["fits_budget"], affordable)
            note = trial.get("measurement", "").lower()
            for word in ("oolong", "order id", "mixed", "per arm", "unresolved"):
                self.assertIn(word, note)
            trial["measurement"] = "Use total orders across drinks."
            self.assertFalse(creative_terms(q, e, plan))

    def test_prepared_control_is_not_the_live_ad(self):
        for n in (374, 598):
            q, e, plan, trial = self.proposal(n)
            base = plan["creative_recommendations_json"][0]
            self.assertIn("prepared", base["reason"].lower())
            self.assertIn("prepared", trial["arms"][0].lower())
            self.assertLess(trial["arms"][0].index("colour"), trial["arms"][0].index("phone-model"))
            base["reason"] = "Use the existing execution as the control."
            self.assertFalse(creative_terms(q, e, plan))

    def test_visual_preflight_and_real_treatment(self):
        for n in (388, 455, 394):
            q, e, plan, trial = self.proposal(n, vision=True)
            self.assertIn("preview", trial.get("preflight", "").lower())
            trial["arms"][1] = "B. Current " + trial["base_ad"] + "."
            self.assertFalse(creative_terms(q, e, plan))
            if n == 394:
                trial["arms"][1] = "B. Omit the time selector."
                self.assertFalse(creative_terms(q, e, plan))

    def test_claim_factual_premise_has_to_be_supported(self):
        q, e, plan, trial = self.proposal(454, vision=True)
        trial["hypothesis"] = "Higher contrast may draw attention to this popular device."
        self.assertFalse(creative_terms(q, e, plan))
        trial["hypothesis"] = "Higher contrast may help shoppers notice the phone."
        self.assertTrue(creative_terms(q, e, plan))
