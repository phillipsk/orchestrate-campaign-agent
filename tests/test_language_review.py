"""Cross-check language attributions against assignment records and served captions."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from comparisons import analyze_comparisons
from evaluation.comparisons import completed_tests
from evaluation.sources import AuditDataset
from main import load_pairs
from metrics import measure


class LanguageReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = AuditDataset(ROOT / "dataset")
        cls.cases = {int(req["case_id"][5:]): (req, evidence)
                     for req, evidence in load_pairs(ROOT / "dataset", True, None)}

    def test_language_direction_and_served_locale(self):
        for case, direction, locale in (
            (388, "Telugu to English", "en-IN"), (455, "English to Telugu", "en-IN"),
            (638, "English to Marathi", "mr-IN"), (639, "English to Marathi", "mr-IN"),
            (640, "English to Telugu", "te-IN"), (641, "English to Telugu", "te-IN"),
            (642, "English to Spanish", "es-US"), (643, "English to Spanish", "es-US"),
        ):
            with self.subTest(case=case):
                req, evidence = self.cases[case]
                test, = analyze_comparisons(req, evidence, measure)
                self.assertIn(f"caption language ({direction})", test["varied"])
                self.assertIn(f"from {direction} with audience setting {locale}", test["finding"])
                if case in (642, 643):
                    self.assertIn("Try the Payment Link workflow in test mode.", test["finding"])
                    self.assertIn("Prueba el proceso de Payment Link en modo de prueba.", test["finding"])
                self.assertEqual("button change" in test["finding"], case == 641)
                source = self.audit.case(req)
                self.assertTrue(completed_tests(req, source, [test]))
                for value in (locale, direction):
                    wrong = dict(test, finding=test["finding"].replace(value, "unknown"))
                    self.assertFalse(completed_tests(req, source, [wrong]))

    def test_same_script_requires_agreement_and_matching_openings(self):
        for old, new in (("English to Spanish", "Spanish to English"),
                         ("Primary ad copy language from English to Spanish.", ""),
                         ("Prueba el proceso", "Texto distinto")):
            with self.subTest(old=old):
                req, evidence = deepcopy(self.cases[642])
                recorded, = analyze_comparisons(req, evidence, measure)
                arm = evidence["comparisons"][1]
                arm["changed_element"] = arm["changed_element"].replace(old, new)
                test, = analyze_comparisons(req, evidence, measure)
                self.assertNotIn("translation", test["finding"])
                self.assertNotIn("caption language", test["varied"][0])
                self.assertFalse(completed_tests(req, evidence, [recorded]))

    def test_other_changes_do_not_imply_a_button_change(self):
        for field, value in (("language", "en-IN"), ("region", "Mumbai")):
            with self.subTest(field=field):
                req, evidence = deepcopy(self.cases[640])
                treatment = evidence["comparisons"][1]["delivery_id"]
                row = next(d for d in evidence["deliveries"] if d["delivery_id"] == treatment)
                row[field] = value
                test, = analyze_comparisons(req, evidence, measure)
                self.assertEqual(test["support"], "whole ad")
                self.assertIn("Translation alone cannot be credited", test["finding"])
                self.assertNotIn("button change", test["finding"])
                self.assertTrue(completed_tests(req, evidence, [test]))
