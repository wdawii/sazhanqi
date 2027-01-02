import json
import unittest
from pathlib import Path

from assetforge.materials import load_material_catalog, material_category, material_item

ROOT = Path(__file__).resolve().parents[2]

EXPECTED = [
    "石", "木", "骨", "牙", "皮", "爪", "贝壳", "壳", "线", "花", "黏土", "鳞", "叶", "水晶",
]
NOT_DROPPED = {"贝壳", "壳", "花"}


class MaterialCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_material_catalog()
        cls.content = json.loads((ROOT / "assets-build" / "content.json").read_text(encoding="utf-8"))
        cls.items = {it["id"]: it for it in cls.content["items"]}

    def test_fourteen_categories_and_eleven_levels(self):
        self.assertEqual(self.catalog["categoryCount"], 14)
        self.assertEqual(self.catalog["levelCount"], 11)
        self.assertEqual(self.catalog["totalItems"], 154)
        self.assertEqual([c["name"] for c in self.catalog["categories"]], EXPECTED)
        self.assertEqual(len({c["key"] for c in self.catalog["categories"]}), 14)
        for category in self.catalog["categories"]:
            self.assertEqual([x["level"] for x in category["levels"]], list(range(1, 12)), category["name"])

    def test_all_entries_match_local_items(self):
        ids = set()
        for category in self.catalog["categories"]:
            self.assertEqual(category["itemType"], 16)
            self.assertEqual(category["inMonsterDrops"], category["name"] not in NOT_DROPPED)
            for level in category["levels"]:
                item = self.items.get(level["itemId"])
                self.assertIsNotNone(item, level)
                self.assertEqual(item["name"], level["itemName"])
                self.assertEqual(item["description"], f"{category['name']}的成分 {level['level']}")
                self.assertEqual(item["type"], 16)
                self.assertEqual(item["icon"], level["icon"])
                self.assertEqual(item["price"], level["price"])
                self.assertNotIn(level["itemId"], ids)
                ids.add(level["itemId"])

    def test_aliases_and_level_lookup(self):
        self.assertEqual(material_category("土")["name"], "黏土")
        self.assertIsNone(material_category("不存在"))
        self.assertEqual(material_item("石", 1)["itemId"], 11800)
        self.assertEqual(material_item("石", 11)["itemName"], "有光晕的红石")
        self.assertIsNone(material_item("石", 12))


if __name__ == "__main__":
    unittest.main()
