"""Adversarial, source-backed commercial controls for the December buyer review."""

from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from evaluation.comparisons import proposed_tests, test_cost as audit_cost, validate_schedule
from evaluation.decision import check_allocation, shared_limit
from evaluation.sources import AuditDataset
from evidence import open_dataset, retrieve
from main import plan
from trials import assess_trial, trial_conclusion, trial_price


class ChangedTerms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = AuditDataset(ROOT / "dataset")
        cls.db = open_dataset(ROOT / "dataset")
        cls.addClassCleanup(cls.db.close)

    def request(self, case, old, new):
        request = self.audit.requests[f"case_{case}"].copy()
        self.assertIn(old, request["question"])
        request["question"] = request["question"].replace(old, new)
        return request

    def solve(self, request):
        result = plan(request, retrieve(self.db, request, self.audit.briefs))
        checks = check_allocation(request, self.audit.case(request), {}, result)
        self.assertTrue(all(checks.values()), checks)
        return result

    def test_no_market_may_exceed(self):
        clause = "There is also a 12% uninstall cap in every funded market."
        req = self.request(442, clause, "No funded market may exceed 12% uninstalls.")
        unrestricted = self.solve(self.request(442, clause, ""))
        self.assertEqual(unrestricted["unallocated_budget_usd"], 0)
        self.assertEqual(self.solve(req)["unallocated_budget_usd"], 20)
        self.assertFalse(check_allocation(req, self.audit.case(req), {}, unrestricted)["objective"])
        ambiguous = self.request(442, clause, "Market review may apply a 12% or 13% limit.")
        ev = retrieve(self.db, ambiguous, self.audit.briefs)
        self.assertTrue(ev["requirements"]["unresolved"])
        self.assertFalse(check_allocation(ambiguous, self.audit.case(ambiguous), {}, unrestricted)["objective"])

    def test_shared_ceiling_continuations(self):
        clause = "The shared cap published and effective on 2026-11-16 is $105."
        old = self.solve(self.request(523, clause, ""))
        self.assertEqual(old["unallocated_budget_usd"], 0)
        published = "The shared cap published and effective on 2026-11-10 was $128."
        revised = "As of 2026-11-16 this ceiling is $105."
        for clauses in ((published, revised), (revised, published)):
            req = self.request(523, f"{published} {clause}", " ".join(clauses))
            self.assertEqual(self.solve(req)["unallocated_budget_usd"], 15)
            self.assertFalse(check_allocation(req, self.audit.case(req), {}, old)["scope_and_ad_caps"])
        for text in ("As of 2026-11-16 this ceiling is awaiting approval.", "Revised amount pending."):
            uncertain = self.request(523, clause, text)
            ev = retrieve(self.db, uncertain, self.audit.briefs)
            self.assertEqual(plan(uncertain, ev)["unallocated_budget_usd"], 120)
            with self.assertRaises(ValueError):
                shared_limit(uncertain)

    def test_guarantee_requires_affirmation(self):
        current = self.solve(self.audit.requests["case_642"])
        self.assertEqual(current["allocations_json"][0]["ad_variant_id"], "ad_191")
        for fragment, replacement in (("confirmed", "never confirmed"), ("confirmed", "has not confirmed"),
                                      ("confirmed", "could not confirm"), ("stays 100", "stays 99"),
                                      ("confirmed", "may have confirmed"),
                                      ("each unresolved checkout", "each unresolved click")):
            with self.subTest(replacement=replacement):
                req = self.request(642, fragment, replacement)
                self.assertEqual(self.solve(req)["allocations_json"][0]["ad_variant_id"], "ad_107")
                self.assertFalse(check_allocation(req, self.audit.case(req), {}, current)["secondary_limit"])

    def test_fee_order_and_exact_boundary(self):
        for fee in ("$6 one-time setup fee", "one-time $6 setup fee", "setup fee of $6"):
            req = self.request(121, "one-time $6 setup fee", fee)
            ev = retrieve(self.db, req, self.audit.briefs)
            self.assertEqual(audit_cost(req["question"]), 60)
            for balance, fits in ((59.99, False), (60, True)):
                quote = assess_trial(req, ev, balance)
                self.assertEqual((quote["estimated_cost_usd"], quote["setup_fee_usd"], quote["fits_budget"]),
                                 (60, 6, fits))
        for reader in (trial_price, audit_cost):
            with self.assertRaises(ValueError):
                reader("$27 per arm plus a setup fee to be confirmed.")

    def test_publication_without_a_start_preserves_quote_but_defers(self):
        req = self.audit.requests["case_426"]
        ev = retrieve(self.db, req, self.audit.briefs)
        control = assess_trial(req, ev, 46)
        self.assertEqual(control["result_date"], "2026-12-14")
        limit = next(l for l in ev["active_limits"] if l["limit_id"] == control["quote_id"])
        limit["reason"] = limit["reason"].replace(
            "London talent clearance for the new overlay begins 2026-12-11.",
            "The contract was signed December 8. Start date awaits approval.")
        quote = assess_trial(req, ev, 46)
        self.assertEqual(quote["estimated_cost_usd"], 46)
        self.assertIsNone(quote["start_date"])
        self.assertIsNone(quote["result_date"])
        self.assertIsNone(quote["selected_slot"])
        self.assertFalse(quote["feasible"])
        self.assertIn("Defer", trial_conclusion(quote))
        self.assertTrue(validate_schedule(quote, req, limit["reason"], 46))
        self.assertFalse(validate_schedule(control, req, limit["reason"], 46))
        for instruction in ("Do not start December 8.", "The test might begin December 8."):
            limit["reason"] = instruction + " " + limit["reason"]
            self.assertEqual(assess_trial(req, ev, 46), quote)
            self.assertTrue(validate_schedule(quote, req, limit["reason"], 46))

    def test_schedule_without_deadline_cannot_invent_one(self):
        req = self.request(426, "The Secret Santa review is on December 13.", "The request arrived December 8.")
        ev = retrieve(self.db, req, self.audit.briefs)
        quote = assess_trial(req, ev, 46)
        note = next(l["reason"] for l in ev["active_limits"] if l["limit_id"] == quote["quote_id"])
        self.assertNotIn("fits_deadline", quote)
        self.assertTrue(validate_schedule(quote, req, note, 46))
        quote["fits_deadline"] = True
        self.assertFalse(validate_schedule(quote, req, note, 46))


class ProposalIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(os.environ.get("SCORED_TRACES", ROOT / "runs/evaluation/scored_traces.jsonl"))
        if not path.exists():
            raise unittest.SkipTest("Set SCORED_TRACES to the recorded scored run")
        cls.audit = AuditDataset(ROOT / "dataset")
        with path.open(encoding="utf-8") as handle:
            cls.rows = {r["request"]["case_id"]: r for r in map(json.loads, handle)
                        if any(t["status"] == "proposed" for t in r["plan"]["comparisons_json"])}

    def proposal(self, case):
        req = self.rows[case]["request"]
        source = self.audit.case(req)
        p = deepcopy(self.rows[case]["plan"])
        self.assertTrue(proposed_tests(req, source, p), case)
        test, = [t for t in p["comparisons_json"] if t["status"] == "proposed"]
        return req, source, p, test

    def test_reversing_the_primary_goal_always_fails(self):
        errors = []
        for case in self.rows:
            req, source, p, test = self.proposal(case)
            rule = test["decision_rule"]
            test["decision_rule"] = rule.replace("reduces cost", "increases cost").replace(
                "increases qualifying outcomes", "reduces qualifying outcomes")
            self.assertNotEqual(test["decision_rule"], rule)
            if proposed_tests(req, source, p):
                errors.append(case)
        self.assertEqual(len(self.rows), 121)
        self.assertEqual(len(errors), 0, errors[:5])

    def test_quote_components_and_authority(self):
        totals, errors = Counter(), []
        for case in self.rows:
            req, source, p, test = self.proposal(case)
            if "estimated_cost_usd" not in test:
                continue
            corruptions = {"quote_id": "ad-limit_24"} if "slots" in test else {"fits_deadline": True}
            if test.get("setup_fee_usd"):
                corruptions["setup_fee_usd"] = 0
            if test.get("fits_budget") is False:
                corruptions["feasible"] = True
            if "media_per_arm_usd" in test:
                corruptions["media_per_arm_usd"] = 0
            for field, value in corruptions.items():
                totals[field] += 1
                before = test.copy()
                test[field] = value
                if proposed_tests(req, source, p):
                    errors.append((case, field))
                test.clear()
                test.update(before)
        self.assertEqual(totals, {"quote_id": 6, "fits_deadline": 14, "setup_fee_usd": 8,
                                  "feasible": 8, "media_per_arm_usd": 18})
        self.assertEqual(errors, [])

    def test_actual_timeline_and_prose_cannot_disagree(self):
        req, source, p, test = self.proposal("case_426")
        original = p["rationale"]
        p["rationale"] = original.replace("2026-12-14", "2026-12-13").replace(
            "Defer the test under the current terms.", "Proceed today.")
        self.assertFalse(proposed_tests(req, source, p))
        for ref in p["evidence_refs_json"]:
            ref["detail"] = ref["detail"].replace("2026-12-14", "2026-12-13")
        self.assertFalse(proposed_tests(req, source, p))
        req, source, p, test = self.proposal("case_433")
        test["slots"][0]["estimated_cost_usd"] = 20
        self.assertFalse(proposed_tests(req, source, p))

    def test_setup_fee_and_media_cannot_be_rebalanced(self):
        req, source, p, test = self.proposal("case_50")
        # Moving the setup fee into the media amount preserves both total and
        # timing. The source still specifies $22 per arm and a $6 setup charge.
        for item in (test, test["slots"][0]):
            item.update(media_per_arm_usd=25, setup_fee_usd=0)
        self.assertFalse(proposed_tests(req, source, p))

    def test_switch_requires_protected_metric_and_settlement(self):
        req, source, p, test = self.proposal("case_121")
        rule = test["decision_rule"]
        for old, replacement in (("<=", ">="), ("after both arms settle", "before both arms settle"),
                                 ("Keep A if inconclusive.", "Keep B if inconclusive.")):
            test["decision_rule"] = rule.replace(old, replacement)
            self.assertNotEqual(test["decision_rule"], rule)
            self.assertFalse(proposed_tests(req, source, p))


if __name__ == "__main__":
    unittest.main()
