"""Independent positive and adverse controls for the placement review."""

from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from creative import frames_for_delivery
from evaluation.clearance import _scene_supported
from main import plan
from placement import prepare_creative
from scenes import actor_query, observation_id, scene_query


class RequiredCues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(os.environ.get("SCORED_TRACES", ROOT / "runs/evaluation/scored_traces.jsonl"))
        if not path.exists():
            raise unittest.SkipTest("Set SCORED_TRACES to the scored observations")
        with path.open(encoding="utf-8") as traces:
            cls.cases = {int(r["request"]["case_id"].split("_")[1]): r for r in map(json.loads, traces)
                         if r["evidence"].get("creative_eligibility")}

    def booking(self, case, *, mutate=None):
        record = deepcopy(self.cases[case])
        request, evidence = record["request"], record["evidence"]
        if mutate:
            mutate(evidence)
        prepare_creative(request, evidence, evidence["media"])
        result = plan(request, evidence)
        booked = {a["ad_variant_id"]: a["allocation_usd"] for a in result["allocations_json"]}
        self.assertEqual(sum(booked.values()) + result["unallocated_budget_usd"], float(request["budget_usd"]))
        return booked, evidence

    def test_required_preview_and_checklist_are_separate_cues(self):
        self.assertEqual(self.booking(326)[0], {"ad_61": 135})
        self.assertEqual(self.booking(599)[0], {"ad_58": 135})
        for line in ("Scheduling checklist", "Open on the scheduled post preview"):
            def drop(e):
                row = next(d for d in e["deliveries"] if d["ad_id"] == "ad_61")
                row["ad_copy"] = row["ad_copy"].replace(line, "")
            with self.subTest(removed=line):
                self.assertFalse(self.booking(326, mutate=drop)[0])

        def add_checklist(e):
            row = next(d for d in e["deliveries"] if d["ad_id"] == "ad_58")
            row["ad_copy"] += "\nScheduling checklist"
        self.assertFalse(self.booking(599, mutate=add_checklist)[0])

    def test_gallery_requires_first_card_then_closeup(self):
        self.assertEqual(self.booking(188)[0], {"ad_34": 118})
        booked, evidence = self.booking(303)
        self.assertEqual(booked, {"ad_33": 150})

        def reorder(e):
            row = next(d for d in e["deliveries"] if d["ad_id"] == "ad_33")
            cards = row["media_path"].splitlines()
            cards[0], cards[1] = cards[1], cards[0]
            row["media_path"] = "\n".join(cards)

        def remove_closeup(e):
            for frames in e["media"].values():
                for frame in frames:
                    if frame["faces"]:
                        frame["colors"].pop("dark red", None)

        def monochrome(e):
            row = next(d for d in e["deliveries"] if d["ad_id"] == "ad_33")
            e["media"][row["media_path"].splitlines()[0]][0]["colors"] = {"blue": .6, "dark": .4}

        for change in (reorder, remove_closeup, monochrome):
            with self.subTest(change=change.__name__):
                self.assertFalse(self.booking(303, mutate=change)[0])
        reference = evidence["creative_eligibility"]["delivery_2160"]["reference"]
        self.assertIn("Card 1 of 8", reference)
        self.assertIn("card 3", reference.lower())
        self.assertNotIn("games, dice", reference)

    def test_language_must_reach_the_offer(self):
        self.assertEqual(self.booking(388)[0], {"ad_216": 120})
        self.assertEqual(self.booking(455)[0], {"ad_217": 120})
        for case, ad, other in ((455, "ad_217", "ad_216"), (388, "ad_216", "ad_217")):
            for keep_offer in (False, True):
                def replace_text(e):
                    ads = {d["ad_id"]: d for d in e["deliveries"]}
                    intro, _ = ads[ad]["ad_copy"].split("?", 1)
                    offer = ads[other]["ad_copy"].split("?", 1)[1] if keep_offer else ""
                    ads[ad]["ad_copy"] = intro + "?" + offer
                with self.subTest(case=case, mixed=keep_offer):
                    self.assertFalse(self.booking(case, mutate=replace_text)[0])

    def test_intro_window_has_its_own_observation_at_transition(self):
        evidence = self.cases[86]["evidence"]
        row = next(d for d in evidence["deliveries"] if d["ad_id"] == "ad_208")
        self.assertIn(1000, frames_for_delivery(row))
        term = evidence["creative_eligibility"][row["delivery_id"]]["reason"]
        self.assertIn("train", scene_query(term, row["brand"]))

    def test_isolated_pack_never_qualifies_for_rider_slot(self):
        for drop_rider in (False, True):
            for false_face in (False, True):
                def change(e):
                    paths = {d["ad_id"]: d["media_path"] for d in e["deliveries"]}
                    if drop_rider:
                        path = paths["ad_208"]
                        e["media"][path] = [f for f in e["media"][path] if f["seconds"] != 1.0]
                    if false_face:
                        path = paths["ad_209"]
                        pack = next(f for f in e["media"][path] if f["seconds"] == 0.5)
                        pack["faces"] = 1
                        pack["scene"]["observation"] = observation_id(path, pack)
                with self.subTest(drop_rider=drop_rider, false_face=false_face):
                    booked, evidence = self.booking(86, mutate=change)
                    self.assertFalse(evidence["creative_eligibility"]["delivery_1996"]["allowed"])
                    self.assertNotIn("ad_209", booked)
                    self.assertEqual(booked, {} if drop_rider else {"ad_208": 160})

    def test_eligible_samples_alone_and_context_loss(self):
        def own_samples(e):
            for d in e["deliveries"]:
                if d["eligible"]:
                    path = d["media_path"]
                    stamps = frames_for_delivery(d)
                    e["media"][path] = [f for f in e["media"][path] if round(1000 * f["seconds"]) in stamps]

        booked, evidence = self.booking(86, mutate=own_samples)
        self.assertEqual(booked, {"ad_208": 160})
        item = evidence["creative_eligibility"]["delivery_1995"]
        row = next(d for d in evidence["deliveries"] if d["delivery_id"] == "delivery_1995")
        actor = actor_query(scene_query(item["reason"], row["brand"]))
        self.assertTrue(_scene_supported(row, item["reason"], item, evidence["media"]))

        def remove_context(e):
            for frame in e["media"][row["media_path"]]:
                if "scene" in frame:
                    frame["scene"]["scores"].pop(actor, None)

        remove_context(evidence)
        self.assertFalse(_scene_supported(row, item["reason"], item, evidence["media"]))
        self.assertFalse(self.booking(86, mutate=remove_context)[0])
        self.assertEqual(self.booking(246)[0], {"ad_206": 125})

    def test_weak_holding_match_cannot_borrow_an_electronics_label(self):
        def weak_hold(e):
            row = next(d for d in e["deliveries"] if d["ad_id"] == "ad_208")
            directive = e["creative_eligibility"][row["delivery_id"]]["reason"]
            frame = next(f for f in e["media"][row["media_path"]] if f["seconds"] == 1.0)
            frame["scene"]["scores"][scene_query(directive, row["brand"])] = -1
            frame["labels"].append("consumer_electronics")
            frame["scene"]["observation"] = observation_id(row["media_path"], frame)

        self.assertFalse(self.booking(86, mutate=weak_hold)[0])

    def test_blocked_arms_show_the_differentiating_evidence(self):
        for case, blocked, cue in ((71, "delivery_1979", "side profile"),
                                   (435, "delivery_2249", "shared meal table"),
                                   (249, "delivery_1532", "Pickup time")):
            with self.subTest(case=case):
                _, evidence = self.booking(case)
                item = evidence["creative_eligibility"][blocked]
                self.assertFalse(item["allowed"])
                self.assertIn(cue, item["reference"])
