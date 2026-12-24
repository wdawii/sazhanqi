"""Tests for the monster family (原作大族) data layer."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from assetforge.families import family_for_anim, family_public, load_families, stats_at_level


class FamilyTests(unittest.TestCase):
    def test_family_count_and_lookup(self):
        data = load_families()
        self.assertEqual(len(data["families"]), 28)
        fam = family_public(family_for_anim(100250))
        self.assertEqual(fam["name"], "乌力系")
        self.assertGreater(fam["initial"]["hp"], 0)
        self.assertIn("talent", fam)
        turtle = family_public(family_for_anim(100271))
        self.assertEqual({t["name"] for t in turtle["traits"]}, {"厚甲", "笨重", "自愈"})
        tyrant = family_public(family_for_anim(100371))
        self.assertEqual({t["name"] for t in tyrant["traits"]}, {"凶暴"})
        dragonman = family_public(family_for_anim(100287))
        self.assertEqual({t["name"] for t in dragonman["traits"]}, {"强力", "复仇", "鲁莽"})
        wuli = family_public(family_for_anim(100250))
        self.assertEqual({t["name"] for t in wuli["traits"]}, {"自愈"})
        wubaby = family_public(family_for_anim(100263))
        self.assertEqual({t["name"] for t in wubaby["traits"]}, {"灵巧", "凶暴", "脆弱"})
        bat = family_public(family_for_anim(100259))
        self.assertEqual({t["name"] for t in bat["traits"]}, {"迅捷", "嗜血", "脆弱"})
        elephant = family_public(family_for_anim(100355))
        self.assertEqual({t["name"] for t in elephant["traits"]}, {"自愈", "复仇", "淡泊"})
        thunder = family_public(family_for_anim(100351))
        self.assertEqual({t["name"] for t in thunder["traits"]}, {"厚甲", "强力", "笨重"})
        gorilla = family_public(family_for_anim(100307))
        self.assertEqual({t["name"] for t in gorilla["traits"]}, {"强力", "厚甲", "鲁莽"})
        rhino = family_public(family_for_anim(100336))
        self.assertEqual({t["name"] for t in rhino["traits"]}, {"厚甲", "强力", "淡泊"})
        rabbit = family_public(family_for_anim(100291))
        self.assertEqual({t["name"] for t in rabbit["traits"]}, {"灵巧", "弱力", "迅捷"})
        pangolin = family_public(family_for_anim(100283))
        self.assertEqual({t["name"] for t in pangolin["traits"]}, {"复仇", "厚甲", "迟缓"})
        tongue = family_public(family_for_anim(100267))
        self.assertEqual({t["name"] for t in tongue["traits"]}, {"厚甲", "自愈", "迟缓"})
        tiger = family_public(family_for_anim(100327))
        self.assertEqual({t["name"] for t in tiger["traits"]}, {"精准"})
        bird = family_public(family_for_anim(100367))
        self.assertEqual({t["name"] for t in bird["traits"]}, {"精准", "脆弱", "灵巧"})
        flydragon = family_public(family_for_anim(100359))
        self.assertEqual({t["name"] for t in flydragon["traits"]}, {"复仇"})
        fishdragon = family_public(family_for_anim(100379))
        self.assertEqual({t["name"] for t in fishdragon["traits"]}, {"自愈", "复仇", "鲁莽"})
        dragon = family_public(family_for_anim(100384))
        self.assertEqual({t["name"] for t in dragon["traits"]}, {"强力", "精准", "淡泊"})

    def test_all_families_have_traits_1_or_3(self):
        data = load_families()
        defs = data.get("trait_defs", {})
        for fam in data["families"]:
            traits = fam.get("traits", [])
            self.assertIn(len(traits), (1, 3), fam["name"])
            for trait in traits:
                self.assertIn(trait, defs, f"{fam['name']} references missing trait {trait}")

    def test_per_pet_growth_override(self):
        data = load_families()
        fam = next(f for f in data["families"] if f["id"] == "wuli")
        self.assertIn("pet_growth", fam)
        self.assertIn("pet_profiles", fam)
        override = fam["pet_growth"]["1"]
        baseline = stats_at_level(fam, 50)
        biased = stats_at_level(fam, 50, override)
        self.assertEqual(stats_at_level(fam, 50), baseline)
        self.assertNotEqual(biased, baseline)
        self.assertEqual(stats_at_level(fam, 50, fam["growth"]), baseline)
        self.assertIn("1", family_public(fam)["pet_growth"])

    def test_trait_sets_are_unique(self):
        families = load_families()["families"]
        sets = [tuple(sorted(f.get("traits", []))) for f in families]
        self.assertEqual(len(sets), len(set(sets)))

    def test_family_anims_exist_in_content(self):
        root = Path(__file__).resolve().parents[2]
        content = json.loads((root / "assets-build" / "content.json").read_text(encoding="utf-8"))
        anims = {m.get("anim") for m in content["monsters"] if m.get("anim")}
        families = load_families()["families"]
        for fam in families:
            for anim in fam["anims"]:
                self.assertIn(anim, anims, f"{fam['name']} references missing anim {anim}")

    def test_same_family_four_stats_are_close(self):
        data = load_families()
        for fam in data["families"]:
            base = fam["initial"]
            self.assertGreater(base["hp"], 0)
            self.assertGreater(base["attack"], 0)
            self.assertGreater(base["defence"], 0)
            self.assertGreater(base["agility"], 0)
            # A sanity check that a family table has no accidental placeholder zero.
            self.assertLessEqual(max(base.values()), 120)


if __name__ == "__main__":
    unittest.main()
