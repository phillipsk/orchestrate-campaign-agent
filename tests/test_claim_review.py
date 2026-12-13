"""Paired controls for synchronized changes to prose, citations and trial evidence."""

from copy import deepcopy
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from comparisons import add_experiment_context
from evaluation.claims import attribution_matches, receipt_matches
from evaluation.comparisons import completed_tests
from evaluation.main import AuditDataset
from evaluation.sources import validate_references
from main import load_pairs, plan


class ClaimReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = AuditDataset(ROOT / "dataset")
        cls.records = {}
        for req, ev in load_pairs(ROOT / "dataset", True, None):
            p = plan(req, ev)
            add_experiment_context(ev, p)
            cls.records[int(req["case_id"][5:])] = (req, ev, p)

    def test_coordinated_count_swaps_in_both_texts(self):
        changed = 0
        for req, _, p in self.records.values():
            if not p["comparisons_json"]:
                continue
            source = self.audit.case(req)
            self.assertTrue(completed_tests(req, source, p["comparisons_json"]))
            self.assertTrue(attribution_matches(source, p))
            analysis = p["comparisons_json"][0]
            arms = analysis["arm_results"]
            if any(a["outcomes"] is None for a in arms):
                continue
            swapped = deepcopy(p)
            counts = [str(a["outcomes"]) for a in arms]
            replacements = dict(zip(counts, reversed(counts)))
            self.rewrite(swapped, lambda text: re.sub(
                r"\b(\d+) qualifying outcomes,", lambda m: replacements[m[1]] + " qualifying outcomes,", text))
            self.assertNotEqual(swapped, p)
            self.assertFalse(completed_tests(req, source, swapped["comparisons_json"]), req["case_id"])
            changed += 1
        self.assertEqual(changed, 91)

    @staticmethod
    def rewrite(p, alter):
        test = p["comparisons_json"][0]
        ref = next(r for r in p["evidence_refs_json"] if r["source_id"] == test["comparison_id"])
        test["finding"] = alter(test["finding"])
        ref["detail"] = alter(ref["detail"])

    def test_prose_must_agree_on_rate_status_and_attribution(self):
        req, _, p = self.records[641]
        source = self.audit.case(req)
        for old, new in (
            ("8.85%) (passes)", "8.85%) (fails)"),
            ("$3.23 per outcome", "$3.41 per outcome"),
            ("80/904", "88/904"),
            ("$723.84 spent", "$733.84 spent"),
            ("+112 outcomes", "+212 outcomes"),
            ("1.59–2.51", "1.65–3.05"),
        ):
            with self.subTest(new=new):
                forged = deepcopy(p)
                self.rewrite(forged, lambda s: s.replace(old, new))
                self.assertNotEqual(p, forged)
                self.assertFalse(completed_tests(req, source, forged["comparisons_json"]))
        for replacement in ("The translation accounts for all 112 additional orders.",
                            "All 112 additional orders came from translating the caption.",
                            "The translation alone explains the entire improvement."):
            with self.subTest(claim=replacement):
                forged = deepcopy(p)
                self.rewrite(forged, lambda s: s.replace(
                    "Translation alone cannot be credited for that difference.", replacement))
                self.assertNotEqual(p, forged)
                self.assertFalse(attribution_matches(source, forged))
        for case in (58, 107, 219, 640, 641):
            req, _, p = self.records[case]
            self.assertTrue(attribution_matches(self.audit.case(req), p))

    def test_pending_pooled_and_separate_observations(self):
        for case, old, new in (
            (58, "pending or missing qualifying", "0 qualifying"),
            (107, "168 qualifying", "88 qualifying"),
            (219, "48 qualifying", "144 qualifying"),
            (219, "32/320", "32/400"),
            (641, "unknown.", "unknown. All credit for the gain belongs to the Telugu caption."),
        ):
            with self.subTest(case=case, replacement=new):
                req, _, p = deepcopy(self.records[case])
                source = self.audit.case(req)
                self.assertTrue(completed_tests(req, source, p["comparisons_json"]))
                self.rewrite(p, lambda text: text.replace(old, new))
                self.assertFalse(completed_tests(req, source, p["comparisons_json"]))

    def test_rationale_identifies_out_of_scope_comparison_batches(self):
        for case, ad, delivery in ((52, "ad_167", "delivery_623"), (219, "ad_146", "delivery_541"),
                                   (541, "ad_187", "delivery_713"), (596, "ad_156", "delivery_579")):
            with self.subTest(case=case):
                req, _, plan = deepcopy(self.records[case])
                self.assertIn(f"For {ad}, {delivery} falls outside", plan["rationale"])
                source = self.audit.case(req)
                self.assertTrue(attribution_matches(source, plan))
                plan["rationale"] = plan["rationale"].replace(delivery, "unknown")
                self.assertFalse(attribution_matches(source, plan))
        # The other Nashik pilot used a deduplicated roster.
        self.assertNotIn("falls outside", self.records[457][2]["rationale"])

    def test_every_signed_restriction_and_unfunded_trial(self):
        terms = trials = 0
        for req, ev, p in self.records.values():
            refs = p["evidence_refs_json"]
            self.assertTrue(validate_references(req, ev, p), req["case_id"])

            def missing(ids):
                altered = dict(p, evidence_refs_json=[r for r in refs if r["source_id"] not in ids])
                self.assertFalse(validate_references(req, ev, altered), req["case_id"])

            for term in ev["active_limits"]:
                missing({term["limit_id"]})
                terms += 1
            if ev["comparisons"]:
                funded = {(a["scope"]["scope_id"], a["ad_variant_id"]) for a in p["allocations_json"]}
                trial = {r["delivery_id"] for r in ev["comparisons"]}
                missing({d[k]["report_id"] for d in ev["deliveries"] if d["delivery_id"] in trial
                         and (d["scope_id"], d["ad_id"]) not in funded for k in ("outcome", "secondary") if d[k]})
                trials += 1
        self.assertEqual((terms, trials), (414, 96))

    def test_unfunded_arm_hold_and_limit_coverage(self):
        for case, drop in ((71, {"ad-limit_819"}), (641, {"outcome-report_5194"}),
                           (641, {"secondary-report_2490"}), (426, {"ad-limit_25"}),
                           (429, None), (470, None)):
            with self.subTest(case=case, drop=drop):
                req, ev, p = deepcopy(self.records[case])
                p["evidence_refs_json"].reverse()
                self.assertTrue(validate_references(req, ev, p))
                p["evidence_refs_json"] = [
                    ref for ref in p["evidence_refs_json"]
                    if (ref["source_id"] == req["case_id"] if drop is None else ref["source_id"] not in drop)]
                self.assertFalse(validate_references(req, ev, p))

    def test_real_id_with_wrong_evidence(self):
        for case, key, replacement in (
            (71, "ad-limit_819", "Only the side profile is approved."),
            (641, "outcome-report_5198", "The Pune orders confirm the Hyderabad translation effect."),
            (641, "outcome-report_5196", "delivery_2480 recorded first paid delivered eligible app order = 244 on 2026-10-31."),
        ):
            with self.subTest(key=key):
                req, ev, p = deepcopy(self.records[case])
                next(r for r in p["evidence_refs_json"] if r["source_id"] == key)["detail"] = replacement
                self.assertFalse(validate_references(req, ev, p))
        req, ev, p = deepcopy(self.records[641])
        refs = {r["source_id"]: r for r in p["evidence_refs_json"]}
        a, b = refs["outcome-report_5196"], refs["outcome-report_5198"]
        a["source_id"], b["source_id"] = b["source_id"], a["source_id"]
        self.assertFalse(validate_references(req, ev, p))
        # There is no obligation to cite incidental Pune history.
        a["source_id"], b["source_id"] = b["source_id"], a["source_id"]
        p["evidence_refs_json"].remove(b)
        self.assertTrue(validate_references(req, ev, p))

    def test_booked_numbers_and_separate_future_action(self):
        req, _, p = deepcopy(self.records[641])
        source = self.audit.case(req)
        p["rationale"] += " Book another placement only if a new budget is approved and both arms settle."
        self.assertTrue(receipt_matches(source, p))
        p["rationale"] = p["rationale"].replace("224 outcomes at $3.23", "244 outcomes at $2.97")
        self.assertFalse(receipt_matches(source, p))


if __name__ == "__main__":
    unittest.main()
