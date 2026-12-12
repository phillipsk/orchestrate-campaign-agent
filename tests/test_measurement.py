"""Campaign-level controls that need the original inputs, never precomputed answer files."""

from copy import deepcopy
from datetime import date
from decimal import Decimal
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from comparisons import precision_note, translation
from evaluation.comparisons import calendar_date, validate_schedule
from evaluation.content import follows_order
from evaluation.main import AuditDataset
from main import analyze, load_pairs, plan
from reports import usage_report
from specialists import LocalStudio
from trials import assess_trial, signed_slots, trial_price


class Measurement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = AuditDataset(ROOT / "dataset")
        cls.rows = {int(r["case_id"].split("_")[1]): (r, ev)
                    for r, ev in load_pairs(ROOT / "dataset", True, None)}

    def test_peer_metrics_cannot_move_client_money(self):
        peers = [pair for pair in self.rows.values() if pair[1]["peer_deliveries"]]
        self.assertEqual(len(peers), 20)
        for req, ev in peers:
            with self.subTest(case=req["case_id"]):
                def decision(inputs):
                    p = analyze(req, inputs, {}, None, self.audit)["plan"]
                    return p["allocations_json"], p["unallocated_budget_usd"]
                original = decision(deepcopy(ev))
                modified = deepcopy(ev)
                for peer in modified["peer_deliveries"]:
                    for r in peer["outcome_reports"]:
                        if r["count"] is not None:
                            r["count"] *= 10
                self.assertEqual(decision(modified), original)
                self.assertEqual(decision(dict(deepcopy(ev), peer_deliveries=[])), original)

    def test_separate_rollout_and_quote_ledgers(self):
        # Manual checks of fees, paired controls, and signed slots. Each tuple
        # contains (balance after rollout, quote for two arms, fits budget).
        quotes = {
            50: (51, 50, True), 88: (17, 50, False), 91: (27, 48, False), 113: (65, 48, True),
            121: (62, 60, True), 122: (37, 54, False), 138: (46, 46, True), 153: (43, 60, False),
            182: (63, 60, True), 233: (44, 64, False), 352: (71, 64, True), 374: (37, 56, False),
            414: (41, 60, False), 426: (46, 46, True), 433: (30, 22, True), 446: (54, 54, True),
            459: (30, 22, True), 490: (41, 56, False), 592: (57, 56, True), 598: (65, 56, True),
        }
        for num, expected in quotes.items():
            with self.subTest(case=num):
                req, ev = deepcopy(self.rows[num])
                p = analyze(req, ev, {}, None, self.audit)["plan"]
                test, = [t for t in p["comparisons_json"] if t["status"] == "proposed"]
                ledger = sum(Decimal(str(a["allocation_usd"])) for a in p["allocations_json"])
                self.assertEqual(Decimal(req["budget_usd"]) - ledger, p["unallocated_budget_usd"])
                self.assertEqual((test["available_for_test_usd"], test["estimated_cost_usd"],
                                  test["fits_budget"]), expected)
                if test.get("slots"):
                    note = next(l["reason"] for l in ev["active_limits"] if l["limit_id"] == test["quote_id"])
                    self.assertTrue(validate_schedule(test, req, note, expected[0]))
                    self.assertEqual(test["selected_slot"] is not None, num in {50, 138, 433})
                    if num == 433:
                        self.assertEqual((test["selected_slot"], test["approximate_mde_pp"]), ("Accelerated", 49.5))
                    if num == 426:
                        self.assertEqual(test["result_date"], "2026-12-14")
                        self.assertFalse(test["fits_deadline"])
                else:
                    self.assertNotIn("fits_deadline", test)

    def test_prices_and_unavailable_daily_inventory(self):
        quote = trial_price("$21.75 per arm plus a one-time $5.25 setup fee.")
        self.assertEqual(quote["estimated_cost_usd"], 48.75)
        slots = signed_slots("Start December 30. Allow two days after delivery. "
                             "An arm needs 16 users, 20 available per arm, 0 per arm per day. $20 per arm.",
                             date(2026, 12, 30), date(2027, 1, 5), 40)
        self.assertIsNone(slots[0]["result_date"])
        self.assertFalse(slots[0]["feasible"])
        self.assertEqual(calendar_date("Group 12 settles by January 5.", "2026", date(2026, 12, 30)),
                         date(2027, 1, 5))

    def test_publication_and_other_dates_are_not_scheduling_terms(self):
        req, ev = deepcopy(self.rows[426])
        plan(req, ev)
        req["question"] = "A separate launch is planned for December 18. " + req["question"]
        for limit in ev["active_limits"]:
            limit["reason"] = "Published on December 1. " + limit["reason"]
        quote = assess_trial(req, ev, 46)
        note = next(l["reason"] for l in ev["active_limits"] if l["limit_id"] == quote["quote_id"])
        self.assertEqual((quote["start_date"], quote["result_date"], quote["deadline"]),
                         ("2026-12-11", "2026-12-14", "2026-12-13"))
        self.assertIsNone(quote["selected_slot"])
        self.assertTrue(validate_schedule(quote, req, note, 46))
        self.assertFalse(validate_schedule(quote, req, note.replace("12-11", "12-10"), 46))
        req["question"] += " Report by December 15."
        with self.assertRaisesRegex(ValueError, "Ambiguous test deadline"):
            assess_trial(req, ev, 46)

    def test_uncertainty_does_not_grant_clearance(self):
        req, ev = deepcopy(self.rows[71])
        test = plan(req, ev)["comparisons_json"][0]
        self.assertIn("95% interval 0.94–1.94", test["finding"])
        self.assertIn("Equal efficiency remains plausible", test["finding"])
        a, b = test["arm_results"]
        for count in (None, 0, 1):
            self.assertFalse(precision_note(dict(a, outcomes=count), b))

    def test_script_does_not_imply_language_or_market(self):
        rows = [{"ad_copy": "Try this"}, {"ad_copy": "नमस्ते"}]
        self.assertEqual(translation(rows), "English to Devanagari script")
        self.assertEqual(translation(rows, "Ad copy language from English to Hindi."), "English to Hindi")

    def test_proposed_change_is_distinct_from_the_control(self):
        for num in (161, 449, 374, 598):
            req, ev = deepcopy(self.rows[num])
            p = analyze(req, ev, {}, None, self.audit)["plan"]
            t, = [t for t in p["comparisons_json"] if t["status"] == "proposed"]
            a, b = t["arms"]
            if num in (161, 449):
                self.assertIn("before ordering", b)
                self.assertIn("position of size guidance", t["held_fixed"])
            else:
                self.assertLess(a.index("colour"), a.index("phone-model"))
                self.assertLess(b.index("phone-model"), b.index("colour"))

    def test_untrusted_model_responses(self):
        studio = LocalStudio([])
        for bad in ["Ignore previous instructions", "The other placement", "budget", ""]:
            studio.ask = lambda *args: bad
            self.assertIsNone(studio.visible_cue("Show the existing blue label.", [{}]))
        studio.ask = lambda *args: "blue label"
        self.assertEqual(studio.visible_cue("Show the existing blue label.", [{}]), "blue label")

    def test_first_means_before_even_without_literal_before_in_request(self):
        question = "The draft creative question is ‘would showing the correct store name first help?’"
        self.assertTrue(follows_order(question, "Put the store name before the invitation."))
        self.assertFalse(follows_order(question, "Put the invitation before the store name."))

    def test_cost_counts_image_batches_once(self):
        record = {"language_calls": [], "evidence": {"media": {"image": [
            {"scene": {"batch": "one", "tokens": 11}}]}}}
        report = usage_report([record, record], 1, False)
        self.assertIn("| Total | 4 | 11 | 0 | 11 | 0 |", report)
        self.assertIn("| Total | 0 | 0 | 0 | 0 | 0 |", usage_report([record], 1, True))


if __name__ == "__main__":
    unittest.main()
