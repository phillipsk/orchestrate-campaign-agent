"""Check proposed experiments against the served medium and signed language."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import specialists
from design import assignment, targeted_change
from evaluation.content import contrast_supported


class ProposalDetails(unittest.TestCase):
    def test_full_frame_scene_and_headline_do_not_require_empty_margins(self):
        row = {"media_path": "still.jpg", "ad_copy": "Check your model."}
        for approval, cue in (("Use the demonstration image.", "open drawers"),
                              ("Display the safety headline.", "written safety headline")):
            base = {"element": "approved placement", "proposed_change": approval}
            _, change = targeted_change({"question": "Test an edit."}, row, base, cue)
            self.assertIn(cue, change)
            self.assertIn("background", change)
            self.assertNotRegex(change, "duration|border|margin")

    def test_still_and_video_emphasis(self):
        request = {"question": "Suggest a future test.", "success_event": "order"}
        row = {"media_path": "still.jpg", "ad_copy": "Compare sizes."}
        base = {"element": "approved placement", "proposed_change": "Use the approved white shoe."}
        element, change = targeted_change(request, row, base, "white shoe")
        self.assertIn("white shoe", change)
        self.assertIn("border", change)
        self.assertNotRegex(change, "duration|contrast")
        test = {"arms": ["A. Current image", "B. " + change], "varied": [element],
                "preflight": "Preview at feed size. Defer if the border covers the product."}
        self.assertTrue(contrast_supported(request, row, test, [], ""))
        test["arms"][1] = "B. Increase background contrast and preserve duration."
        self.assertFalse(contrast_supported(request, row, test, [], ""))
        row["media_path"] = "clip.mp4"
        _, change = targeted_change(request, row, base, "white shoe")
        self.assertIn("duration", change)
        self.assertNotIn("border", change)
        test["arms"][1] = "B. " + change
        test["preflight"] = "Preview the served cut. Keep the cue for the same interval. Defer if obscured."
        self.assertTrue(contrast_supported(request, row, test, [], ""))
        del test["preflight"]
        self.assertFalse(contrast_supported(request, row, test, [], ""))

    def test_verbatim_approved_subject_after_model_abstention(self):
        for signoff, expected in [
            ("The image shows the tilted dresser and open drawers.", "tilted dresser and open drawers"),
            ("The cut needs the opening shot with the presenter at a laptop.", "presenter at a laptop"),
            ("The spot requires the purple title card to be readable.", "purple title card"),
            ("The slot requires the draft with its Highlights section visible.", "draft with its Highlights section"),
            ("The cut must fit the slot and show the order-ahead message.", "order-ahead message"),
            ("The slot is cleared only if the starting monthly price and four-line qualifier "
             "are both legible on screen.", "starting monthly price and four-line qualifier"),
            ("The video must not show the old offer.", None),
            ("The slot requires the lower monthly price.", None),
            ("The spot needs the $50 discount.", None),
        ]:
            with self.subTest(signoff=signoff):
                self.assertEqual(specialists.approved_subject(signoff), expected)

    def test_assignment_and_hypothesis_follow_the_client(self):
        brief = {"text": "Get small merchants to try the checkout. Each merchant uses a test account.\n"
                         "**Qualifying outcome** The first checkout."}
        self.assertIn("each eligible merchant", assignment({"brief": brief}))
        brief["text"] = "Get developers and maintainers to try the tool.\n**Qualifying outcome** First result."
        self.assertIn("each eligible developer or maintainer", assignment({"brief": brief}))
        brief["text"] = "**Qualifying outcome** One event per household."
        self.assertIn("each eligible household", assignment({"brief": brief}))
        line = "Seeing the van early may help commuters picture their route."
        self.assertFalse(specialists.grounded_premise(line, "Book a van for work."))
        self.assertTrue(specialists.grounded_premise(line, "Compare options for commuters."))
        self.assertFalse(specialists.grounded_premise(
            "Highlighting the image may increase perceived eligibility for a kit.", "Check your model."))
