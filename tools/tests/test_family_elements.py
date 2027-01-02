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

    def test_bias_applies_only_to_original_pets(self):
        self.assertEqual(self.db["totals"]["bias_eligible"], 140)
        for fam in self.families:
            eligible = [m for m in fam["members"] if m["bias_eligible"]]
            self.assertEqual(fam["bias_eligible_count"], len(eligible))
            for member in fam["members"]:
                if member["is_original"] and member["pet_flag"]:
                    self.assertTrue(member["bias_eligible"])
                    self.assertIsNotNone(member["growth"])
                    self.assertIsNotNone(member["growth_bias"])
                else:
                    self.assertFalse(member["bias_eligible"])
                    self.assertIsNone(member["growth"])

    def test_family_mean_and_three_stat_sum_preserved(self):
        for fam in self.families:
            eligible = [m for m in fam["members"] if m["bias_eligible"]]
            base = fam["baseline"]["growth"]
            for stat in ("hp", "attack", "defence", "agility"):
                mean = sum(m["growth"][stat] for m in eligible) / len(eligible)
                self.assertAlmostEqual(mean, base[stat], places=6, msg=(fam["name"], stat))
            for member in eligible:
                g = member["growth"]
                total = g["attack"] + g["defence"] + g["agility"]
                expected = base["attack"] + base["defence"] + base["agility"]
                self.assertAlmostEqual(total, expected, places=6, msg=(fam["name"], member["id"]))

    def test_hp_compensation_scale(self):
        self.assertEqual(self.db["bias_rule"]["hp_scale"], 6.0)

    def test_gallery_excludes_npc_and_event_variants(self):
        import re
        gallery = (ROOT / "docs" / "family-gallery.html").read_text(encoding="utf-8")
        normal = [m for fam in self.families for m in fam["members"]
                  if m["pet_flag"] == 1 and m["is_original"] and m.get("growth")]
        self.assertEqual(len(normal), 140)
        self.assertEqual(gallery.count('<div class="member">'), 140)
        self.assertEqual(gallery.count('<div class="mgrowth muted">'), 0)
        self.assertNotIn('（事件/NPC 变体）', gallery)
        self.assertIn('28 族 / 140 成员 / 34 种元素配置', gallery)
        profiles = {m["element_profile"] for m in normal}
        self.assertEqual(len(profiles), 34)
        for fam in self.families:
            members = [m for m in fam["members"] if m["pet_flag"] == 1 and m["is_original"] and m.get("growth")]
            summary = f'<summary>元素成员 {len(members)} · {len({m["element_profile"] for m in members})} 种属性配置 · {len(members)} 条有成长</summary>'
            self.assertIn(summary, gallery, fam["name"])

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
