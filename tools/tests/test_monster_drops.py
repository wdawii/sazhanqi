import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class MonsterDropTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.drops = json.loads((ROOT / "assets-build" / "monster-drops.json").read_text(encoding="utf-8"))
        cls.materials = json.loads((ROOT / "assets-build" / "materials.json").read_text(encoding="utf-8"))
        cls.categories = {c["name"] for c in cls.materials["categories"]}

    def test_manifest_covers_monster_drop_rows(self):
        self.assertEqual(self.drops["version"], 1)
        self.assertEqual(self.drops["monsterCount"], 712)
        self.assertEqual(len(self.drops["monsters"]), 712)
        self.assertIn("251", self.drops["monsters"])
        self.assertEqual(self.drops["monsters"]["251"], ["石", "木", "肉", "鱼", "米"])

    def test_drop_categories_cover_eleven_equipment_materials(self):
        found = {name for names in self.drops["monsters"].values() for name in names} & self.categories
        self.assertEqual(found, self.categories - {"贝壳", "壳", "花"})
        self.assertEqual(len(found), 11)
        self.assertEqual({name for name in self.drops["monsters"]["251"] if name in self.categories}, {"石", "木"})
        self.assertNotIn("肉", self.categories)

    def test_all_drop_names_are_nonempty_strings(self):
        for monster_id, names in self.drops["monsters"].items():
            self.assertTrue(monster_id.isdigit())
            self.assertTrue(names)
            self.assertTrue(all(isinstance(name, str) and name.strip() for name in names))


if __name__ == "__main__":
    unittest.main()
