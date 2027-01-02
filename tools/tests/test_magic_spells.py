import json
import unittest
from pathlib import Path

from assetforge import config
from assetforge.game_content import GameContent
from assetforge.server.tables import Skill, _parse_magic_effect, _parse_skills, _standard_spirit_mp

ROOT = Path(__file__).resolve().parents[2]


class MagicSpellTests(unittest.TestCase):
    def test_heal_and_status_effect_metadata(self):
        self.assertEqual(_parse_magic_effect("MAGIC_Recovery", "80", 80)[:2], ("heal", ""))
        status = _parse_magic_effect("MAGIC_StatusChange", "毒 turn 3 成 20", 0)
        self.assertEqual(status[0:2], ("status", "poison"))
        self.assertEqual(status[2:4], (3, 20))
        cleanse = _parse_magic_effect("MAGIC_StatusRecovery", "全", 0)
        self.assertEqual(cleanse[0:2], ("cleanse", "all"))

    def test_skill_rows_keep_magic_id_and_target(self):
        rows = [
            ["治愈的精灵 Lv1", "耐久力回复 80 (自己)", "MAGIC_Recovery", "80", "0", "0", "0", "0", ""],
            ["猛毒的精灵 Lv1", "中毒状态 3回合前后 (单人)", "MAGIC_StatusChange", "毒 turn 3 成 20", "130", "1", "1", "0", ""],
        ]
        skills = _parse_skills(rows)
        heal = skills[0]
        self.assertEqual((heal.magic_id, heal.effect_kind, heal.target_type, heal.effect_power), (0, "heal", 0, 80))
        poison = skills[1]
        self.assertEqual((poison.magic_id, poison.effect_kind, poison.effect_status, poison.effect_duration, poison.effect_chance), (130, "status", "poison", 3, 20))

    def test_portable_items_include_active_spirit_metadata(self):
        with GameContent(config.GAME_CONTENT_DB) as db:
            items = {it["id"]: it for it in db.all_items()}
        self.assertEqual(items[841]["name"], "美鲁菲之兜五")
        self.assertEqual(items[841]["spell"]["kind"], "cleanse")
        self.assertEqual(items[841]["spell"]["status"], "poison")
        self.assertEqual(items[841]["spell"]["mp"], 3)
        self.assertEqual(items[1011]["spell"]["kind"], "heal")
        self.assertEqual(items[1011]["spell"]["power"], 80)
        self.assertEqual(items[4]["spell"]["status"], "drunk")
        self.assertEqual(items[4]["spell"]["mp"], 0)
        self.assertEqual(items[912]["spell"]["mp"], 9)
        self.assertEqual(items[1113]["spell"]["mp"], 20)
        self.assertEqual(items[1257]["spell"]["mp"], 4)

    def test_missing_confusion_and_fire_levels_are_filled(self):
        with GameContent(config.GAME_CONTENT_DB) as db:
            items = {it["id"]: it for it in db.all_items()}
            self.assertEqual(items[3]["name"], "迪所斯之斧一")
            self.assertEqual((items[3]["spell"]["kind"], items[3]["spell"]["status"],
                              items[3]["spell"]["chance"], items[3]["spell"]["duration"],
                              items[3]["spell"]["mp"]), ("status", "confusion", 20, 3, 0))
            self.assertEqual((items[23]["spell"]["chance"], items[23]["spell"]["mp"]), (25, 2))
            self.assertEqual((items[13]["spell"]["target"], items[13]["spell"]["aoe"],
                              items[13]["spell"]["chance"], items[13]["spell"]["mp"]), (8, True, 20, 4))
            self.assertEqual((items[1252]["spell"]["kind"], items[1252]["spell"]["element"],
                              items[1252]["spell"]["power"], items[1252]["spell"]["duration"],
                              items[1252]["spell"]["mp"]), ("field", "fire", 60, 3, 2))
            shop = json.loads(db.runtime_npc(1001, 17, 13))
            self.assertTrue({3, 23, 13} <= {row["id"] for row in shop["shop"]})
            item_shop = json.loads(db.runtime_npc(1002, 18, 15))
            self.assertIn(1252, {row["id"] for row in item_shop["shop"]})

    def test_standard_mp_cost_table(self):
        def skill(name, kind):
            return Skill(id=0, name=name, description="", code="", power=0, level=0, effect_kind=kind)
        self.assertEqual(_standard_spirit_mp(skill("治愈的精灵 Lv5", "heal")), 17)
        self.assertEqual(_standard_spirit_mp(skill("滋润的精灵 Lv5", "heal")), 24)
        self.assertEqual(_standard_spirit_mp(skill("恩惠的精灵Lv5", "heal")), 60)
        self.assertEqual(_standard_spirit_mp(skill("复活精灵 Lv4", "revive")), 65)
        self.assertEqual(_standard_spirit_mp(skill("猛毒的精灵 Lv5", "status")), 8)
        self.assertEqual(_standard_spirit_mp(skill("毒雾的精灵 Lv5", "status")), 14)
        self.assertEqual(_standard_spirit_mp(skill("混乱的精灵 Lv5", "status")), 8)
        self.assertEqual(_standard_spirit_mp(skill("混迷的精灵 Lv5", "status")), 12)
        self.assertEqual(_standard_spirit_mp(skill("净化精灵(毒)Lv2", "cleanse")), 9)
        self.assertEqual(_standard_spirit_mp(skill("净化精灵(剧毒)Lv2", "cleanse")), 15)
        self.assertEqual(_standard_spirit_mp(skill("高等净化精灵Lv2", "cleanse")), 21)
        self.assertEqual(_standard_spirit_mp(skill("大地的精灵 Lv5", "field")), 10)
        self.assertEqual(_standard_spirit_mp(skill("调和的精灵", "field")), 2)
        self.assertEqual(_standard_spirit_mp(skill("彩虹的精灵", "reverse")), 20)
        self.assertEqual(_standard_spirit_mp(skill("极光的精灵", "reverse")), 40)

if __name__ == "__main__":
    unittest.main()


class ElementSystemTests(unittest.TestCase):
    def test_family_public_elements_are_ten_integer_points(self):
        from assetforge.families import family_public, load_families
        for family in load_families()["families"]:
            public = family_public(family)
            vals = public["elements"]
            self.assertEqual(sum(vals.values()), 10, family["name"])
            self.assertTrue(all(isinstance(v, int) for v in vals.values()), family["name"])
            for profile in public["pet_profiles"].values():
                total = 0
                for part in profile.split("/"):
                    total += int(part[-1]) if len(part) == 2 else int(part[1:])
                self.assertEqual(total, 10, family["name"])

    def test_field_and_reverse_skills(self):
        self.assertEqual(_parse_magic_effect("MAGIC_FieldAttChange", "地 60  turn 3", 0)[0], "field")
        self.assertEqual(_parse_magic_effect("MAGIC_AttReverse", "", 0)[0], "reverse")

    def test_no_element_equipment_or_legacy_element_field(self):
        import re
        data = json.loads((ROOT / "assets-build" / "content.json").read_text(encoding="utf-8"))
        equipment = {0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 13, 15, 17, 18, 27}
        for it in data["items"]:
            if it.get("type") in equipment:
                self.assertIsNone(re.search(r"\[[地水火风]\]", it.get("name", "")), it.get("name"))
            self.assertNotIn("element", it)
        with GameContent(config.GAME_CONTENT_DB) as db:
            items = db.all_items()
        self.assertTrue(any(it.get("spell", {}).get("kind") == "field" for it in items if it.get("spell")))

    def test_portable_item_shop_sells_field_accessories(self):
        with GameContent(config.GAME_CONTENT_DB) as db:
            shop = json.loads(db.runtime_npc(1002, 18, 15))
        ids = {it["id"]: it for it in shop["shop"]}
        self.assertEqual(ids[1250]["spell"]["kind"], "field")
        self.assertEqual(ids[1250]["spell"]["element"], "earth")
