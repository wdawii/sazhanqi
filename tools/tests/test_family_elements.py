"""Consistency checks for the generated per-pet element database."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "assets-build" / "family-elements.json"
ELEMENT_KEYS = ("earth", "water", "fire", "wind")


class FamilyElementTests(unittest.TestCase):
    def setUp(self):
        self.db = json.loads(DB_PATH.read_text(encoding="utf-8"))
        self.families = self.db["families"]

    def test_counts(self):
        self.assertEqual(len(self.families), 28)
        self.assertEqual(self.db["totals"]["families"], 28)
        self.assertEqual(self.db["totals"]["members"], 268)
        self.assertEqual(self.db["totals"]["pets"], 153)

    def test_members_have_element_vectors(self):
        for fam in self.families:
            self.assertEqual(fam["member_count"], len(fam["members"]))
            self.assertEqual(fam["pet_count"], sum(1 for m in fam["members"] if m["pet_flag"]))
            for member in fam["members"]:
                values = [member["elements"][key] for key in ELEMENT_KEYS]
                self.assertEqual(member["element_total"], sum(values))
                self.assertTrue(all(0 <= value <= 100 for value in values))

    def test_profile_groups_match_members(self):
        for fam in self.families:
            member_ids = {m["id"] for m in fam["members"]}
            grouped = set()
            for profile in fam["profiles"]:
                self.assertEqual(profile["count"], len(profile["member_ids"]))
                self.assertEqual(profile["pet_count"], sum(1 for mid in profile["member_ids"]
                                                           if next(m for m in fam["members"] if m["id"] == mid)["pet_flag"]))
                grouped.update(profile["member_ids"])
            self.assertEqual(grouped, member_ids)
            self.assertEqual(fam["unique_profile_count"], len(fam["profiles"]))


if __name__ == "__main__":
    unittest.main()
