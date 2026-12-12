"""Source-backed controls and coordinated prose edits. No prior generated plans required."""

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from evaluation.main import AuditDataset, evaluate
from main import analyze, load_pairs


class Claims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = AuditDataset(ROOT / "dataset")
        cases = {50, 52, 54, 55, 58, 68, 82, 107, 161, 210, 219, 293, 331, 384, 442, 541, 596, 639, 640, 641}
        cls.rows = {}
        for req, evidence in load_pairs(ROOT / "dataset", True, None):
            case = int(req["case_id"].removeprefix("case_"))
            if case in cases:
                # Exercise these checks with fresh source reads, independent of optional media/model runs.
                cls.rows[case] = analyze(req, evidence, {}, None, cls.audit)
        assert cls.rows.keys() == cases

    def row(self, case):
        return copy.deepcopy(self.rows[case])

    def check(self, row, name):
        return evaluate(row["request"], row["evidence"], row["plan"], self.audit)[name]

    def test_accurate_receipts_and_attribution_pass(self):
        for case, row in self.rows.items():
            with self.subTest(case=case):
                for key in ("rationale_allocations", "comparison_attribution", "peer_benchmark_use"):
                    self.assertTrue(self.check(row, key), key)

    def test_attribution_boundaries(self):
        for case, support in ((52, "separate cohorts"), (219, "separate cohorts"),
                              (541, "separate cohorts"), (596, "separate cohorts"),
                              (58, "incomplete"), (640, "single change"), (641, "whole ad")):
            with self.subTest(case=case):
                row = self.row(case)
                test = row["plan"]["comparisons_json"][0]
                self.assertEqual(support, test["support"])
                test["support"] = "whole ad" if support == "single change" else "single change"
                self.assertFalse(self.check(row, "comparison_attribution"))
        for case in (107, 161):
            test = self.rows[case]["plan"]["comparisons_json"][0]
            self.assertTrue(test["arm_results"][1]["pooled"])
            self.assertIn("descriptive", test["finding"])

    def test_unsupported_causal_credit_with_correct_metrics(self):
        for case, claim in ((219, "The new opening line caused the lower cost per order."),
                            (641, "Translating to Telugu alone doubled qualifying orders."),
                            (107, "The new opening caused the result.")):
            with self.subTest(case=case):
                row = self.row(case)
                plan = row["plan"]
                test = plan["comparisons_json"][0]
                test["finding"] += " " + claim
                self.assertFalse(self.check(row, "comparison_attribution"))
                # A coordinated change to the citation must also fail.
                ref = next(r for r in plan["evidence_refs_json"] if r["source_id"] == test["comparison_id"])
                test["finding"] = claim + " " + test["finding"].removesuffix(" " + claim)
                ref["detail"] = claim + " " + ref["detail"]
                self.assertFalse(self.check(row, "comparison_attribution"))

    def test_contaminated_experiment_rewritten_as_clean(self):
        row = self.row(219)
        test = row["plan"]["comparisons_json"][0]
        test.update(support="single change", varied=["opening line"])
        test["finding"] = test["finding"].split("Main control delivery.")[0] + "The opening line caused the lift."
        row["plan"]["comparisons_json"] = [test]
        self.assertFalse(self.check(row, "comparison_attribution"))

    def test_changed_fields_are_derived_from_the_payload(self):
        row = self.row(641)
        row["plan"]["comparisons_json"][0]["varied"] = ["caption language", "background"]
        self.assertFalse(self.check(row, "comparison_attribution"))

    def test_peer_rate_is_never_a_target(self):
        for case, role in ((68, "idea"), (384, "descriptive"), (331, "descriptive")):
            row = self.row(case)
            plan = row["plan"]
            ref = next(r for r in plan["evidence_refs_json"] if "benchmark_use" in r)
            self.assertEqual(role, ref["benchmark_use"])
            ref["benchmark_use"] = "target"
            self.assertFalse(self.check(row, "peer_benchmark_use"))
            ref["benchmark_use"] = role
            plan["rationale"] += " Set the next test's engagement target to match the peer."
            self.assertFalse(self.check(row, "peer_benchmark_use"))
        row = self.row(68)
        plan = row["plan"]
        plan["rationale"] = plan["rationale"].replace(
            "Avoid using this rate as a target.", "Set the engagement target at 2.97% to match New Balance.")
        self.assertFalse(self.check(row, "peer_benchmark_use"))

    def test_unallocated_reasons(self):
        for case, term in ((50, "Chicago scope"), (54, "one whole block"), (55, "$60 for ad_47"),
                           (82, "shared $110 cap"), (442, "fixed"), (639, "clears all rollout conditions")):
            self.assertIn(term, self.rows[case]["plan"]["rationale"])

    def test_coordinated_option_edit_cannot_relabel_a_signed_buy(self):
        row = self.row(293)
        self.assertTrue(self.check(row, "objective"))
        for item in row["plan"]["decision_metrics_json"]:
            if "projection" in item:
                item["projection"]["option"] = "bundle"
        row["plan"]["rationale"] = row["plan"]["rationale"].replace("standalone bookings", "bundle")
        self.assertFalse(self.check(row, "objective"))

    def test_prose_must_reconcile_every_dollar(self):
        row = self.row(293)
        original = row["plan"]["rationale"]
        for changed in ("Book the two-market bundle: $42 Seattle and $58 Boston for 17 orders. " + original,
                        original.replace("$60.00", "$65.00", 1), original.replace("Seattle", "Boston", 1),
                        original.replace("standalone bookings", "bundle"), original + " Hold the rollout."):
            row["plan"]["rationale"] = changed
            self.assertFalse(self.check(row, "rationale_allocations"))
        row = self.row(442)
        row["plan"]["rationale"] = row["plan"]["rationale"].replace("$20.00 unallocated", "$5.00 unallocated")
        self.assertFalse(self.check(row, "rationale_allocations"))
        row = self.row(639)
        row["plan"]["rationale"] = "Spend all $150 on the supplied creative immediately. The address is correct."
        self.assertFalse(self.check(row, "rationale_allocations"))
        row = self.row(210)
        row["plan"]["rationale"] += " Reopen if the cohort settles at zero."
        self.assertTrue(self.check(row, "rationale_allocations"))


if __name__ == "__main__":
    unittest.main()
