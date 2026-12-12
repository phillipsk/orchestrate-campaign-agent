"""Dated contract probes. Read original sources, change only in-memory terms or reports."""

import re
import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "review"))

from check_budgets import optimum, verify
from evaluation.decision import check_allocation, net_unit
from evaluation.sources import AuditDataset
from evidence import open_dataset, retrieve
from main import plan


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = AuditDataset(ROOT / "dataset")
        cls.db = open_dataset(ROOT / "dataset")
        cls.addClassCleanup(cls.db.close)

    def request(self, number, before=None, after=None):
        request = self.audit.requests[f"case_{number}"].copy()
        if before:
            self.assertIn(before, request["question"])
            request["question"] = request["question"].replace(before, after)
        return request

    def solve(self, request):
        evidence = retrieve(self.db, request, self.audit.briefs)
        result = plan(request, evidence)
        # Check against an independent read of the new terms. Comparing the
        # question with its original CSV text would trivially fail every edit.
        checks = check_allocation(request, self.audit.case(request), {}, result)
        self.assertTrue(all(checks.values()), checks)
        return result

    def booked(self, result):
        return {line["ad_variant_id"]: line["allocation_usd"] for line in result["allocations_json"]}

    def test_local_and_account_limits(self):
        original = "There is also a 12% uninstall cap in every funded market."
        for clause in (
            "Each funded market must also keep uninstalls at or below 12%.",
            "The per-market uninstall ceiling is 12%.",
            "Do not exceed 12% uninstalls in any market.",
        ):
            with self.subTest(clause=clause):
                request = self.request(442, original, clause)
                bundle = self.solve(request)
                self.assertEqual(self.booked(bundle), {"ad_13": 42, "ad_12": 58})
                self.assertEqual(bundle["unallocated_budget_usd"], 20)
                self.assertIn("Seattle at 3/20 (15.00%)", bundle["rationale"])
                unrestricted = self.solve(self.request(442, original, ""))
                self.assertEqual(self.booked(unrestricted), {"ad_13": 60, "ad_12": 60})
                self.assertFalse(check_allocation(request, self.audit.case(request), {}, unrestricted)["objective"])
        self.assertEqual(self.booked(self.solve(self.request(293))), {"ad_13": 60, "ad_12": 60})

    def test_group_price_revisions(self):
        request = self.request(82)
        original = re.search(r"The shared cap covers .*?is \$110\.", request["question"])[0]
        for clause in (
            "ad_135 and ad_136 draw on one combined ceiling: $133 as of 2026-09-29, revised to $110 on 2026-10-05.",
            "The joint spending limit for ad_136 and ad_135 was $110 on 2026-10-05 and $133 on 2026-09-29.",
            "ad_135 and ad_136 share a cap. Effective 2026-10-05 it is $110. Revised 2026-10-07 to $150.",
        ):
            with self.subTest(clause=clause):
                changed = self.request(82, original, clause)
                result = self.solve(changed)
                self.assertEqual(self.booked(result), {"ad_135": 72, "ad_136": 38})
                self.assertEqual(result["unallocated_budget_usd"], 15)
                excessive = self.solve(self.request(82, original, ""))
                checks = check_allocation(changed, self.audit.case(changed), {}, excessive)
                self.assertFalse(checks["scope_and_ad_caps"])
        self.assertEqual(self.solve(self.request(165))["unallocated_budget_usd"], 0)
        unclear = self.request(82, original, "The joint limit for ad_135 and ad_136 is awaiting signoff.")
        evidence = retrieve(self.db, unclear, self.audit.briefs)
        self.assertTrue(evidence["requirements"]["unresolved"])
        self.assertEqual(plan(unclear, evidence)["unallocated_budget_usd"], 125)

    def test_budget_cross_check(self):
        request = self.request(82)
        result = self.solve(request)
        source = self.audit.case(request)
        trace = {"plan": result, "evidence": {"creative_eligibility": {}}}
        self.assertIsNone(verify(request, source, trace))
        # Shift one dollar to a weaker ad without breaking any spending limit.
        result["allocations_json"][0]["allocation_usd"] -= 1
        result["allocations_json"][1]["allocation_usd"] += 1
        self.assertIn("better allocation", verify(request, source, trace))
        # A new shared cap crossing a scope could make greedy fill suboptimal.
        caps = [([1, 1, 1], 200), ([1, 1, 0], 100), ([1, 0, 1], 100),
                ([-1, 0, 0], 0), ([0, -1, 0], 0), ([0, 0, -1], 0)]
        self.assertIsNone(optimum([10, 9, 9], caps, [0, 100, 100]))
        self.assertIn("better allocation", optimum([10, 9, 9], caps, [100, 0, 0]))

    def test_partial_window_is_bounded_by_records(self):
        for clause in ("maximum possible rate", "upper bound on the rate", "least favorable rate"):
            with self.subTest(clause=clause):
                request = self.request(642, "worst-case rate", clause)
                request["question"] = request["question"].replace("audit handoff records", "reviewer found")
                result = self.solve(request)
                self.assertEqual(self.booked(result), {"ad_191": 140})
                span = next(m["secondary"] for m in result["decision_metrics_json"]
                            if m["secondary"]["status"] == "partial_window")
                self.assertEqual((span["lower_bound"], span["upper_bound"]), (0, 2))
        self.assertEqual(self.booked(self.solve(self.request(643))), {"ad_107": 140})
        unsupported = self.request(642, "at most one misroute", "an unknown number of misroutes")
        self.assertEqual(self.booked(self.solve(unsupported)), {"ad_107": 140})

    def test_signed_counts_override_newer_dashboard(self):
        for clause in ("signed 7-day reconciliation", "signed weekly reconciliation",
                       "reconciliation signed for seven days"):
            with self.subTest(clause=clause):
                request = self.request(164, "signed seven-day reconciliation", clause)
                result = self.solve(request)
                first = next(m for m in result["decision_metrics_json"] if m["scope"]["scope_id"] == "scope_400"
                             and m["ad_variant_id"] == "ad_01")
                self.assertEqual(first["outcomes"], 23)
                self.assertEqual(self.booked(result), {"ad_01": 120})
                first["outcomes"] = 27
                self.assertFalse(check_allocation(request, self.audit.case(request), {}, result)["decision_metrics"])
        self.assertEqual(self.booked(self.solve(self.request(323))), {"ad_05": 120})

    def test_revised_price_per_product(self):
        request = self.request(36)
        request["question"] = (
            "The signed contribution terms published and effective on 2026-12-17 are $99 for ad_09. "
            "The signed contribution terms published and effective on 2026-12-13 are $11 for ad_09. "
            + request["question"]
        )
        self.assertEqual(net_unit(request, "ad_09"), 22)
        self.assertEqual(net_unit(request, "ad_11"), 25)
        self.assertEqual(self.booked(self.solve(request)), {"ad_09": 125})

    def test_tied_fixed_options_and_projection_basis(self):
        # Both options project 20 orders. Each is defensible, including the
        # standalone pair that a dictionary keyed by order count would lose.
        request = self.request(293, "Boston ad_12 for 7.", "Boston ad_12 for 10.")
        result = self.solve(request)
        self.assertEqual(self.booked(result), {"ad_13": 42, "ad_12": 58})
        other = self.solve(self.request(293))
        evidence = retrieve(self.db, request, self.audit.briefs)
        source = deepcopy(self.audit.case(request))
        self.assertTrue(all(check_allocation(request, source, {}, other).values()))
        for rows in (source["deliveries"], evidence["deliveries"]):
            next(row for row in rows if row["ad_id"] == "ad_13")["secondary"]["numerator"] = 8
        projected = plan(request, evidence)
        self.assertEqual(self.booked(projected), self.booked(result))
        self.assertTrue(all(check_allocation(request, source, {}, projected).values()))
        changed = deepcopy(projected)
        first = next(m for m in changed["decision_metrics_json"] if m.get("projection"))
        first["projection"]["outcomes"] += 1
        self.assertFalse(check_allocation(request, source, {}, changed)["objective"])


if __name__ == "__main__":
    unittest.main()
