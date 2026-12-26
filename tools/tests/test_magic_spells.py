import json
import unittest
from pathlib import Path

from assetforge.server.tables import _parse_magic_effect, _parse_skills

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
        path = ROOT / "game-runtime" / "web" / "api" / "play" / "items" / "all.json"
        items = {it["id"]: it for it in json.loads(path.read_text(encoding="utf-8"))["items"]}
        self.assertEqual(items[841]["name"], "美鲁菲之兜五")
        self.assertEqual(items[841]["spell"]["kind"], "cleanse")
        self.assertEqual(items[841]["spell"]["status"], "poison")
        self.assertEqual(items[841]["spell"]["mp"], 3)
        self.assertEqual(items[1011]["spell"]["kind"], "heal")
        self.assertEqual(items[1011]["spell"]["power"], 80)
        self.assertEqual(items[4]["spell"]["status"], "drunk")


if __name__ == "__main__":
    unittest.main()
