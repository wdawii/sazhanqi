import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RECIPES = {
    "claw": (0, ["牙", "皮"]),
    "axe": (1, ["石", "骨"]),
    "club": (2, ["木", "线", "骨"]),
    "spear": (3, ["石", "木"]),
    "bow": (4, ["木", "线"]),
    "boomerang": (17, ["木", "皮"]),
    "throwaxe": (18, ["石", "线"]),
    "helm": (6, ["骨", "皮"]),
    "hat": (6, ["线", "皮", "黏土"]),
    "armor": (7, ["石", "皮"]),
    "clothes": (7, ["线", "皮"]),
}


class CraftingRecipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "assets-build" / "recipes.json").read_text(encoding="utf-8"))
        cls.content = json.loads((ROOT / "assets-build" / "content.json").read_text(encoding="utf-8"))
        cls.items = {it["id"]: it for it in cls.content["items"]}
        cls.recipes = {r["key"]: r for r in cls.data["recipes"]}

    def test_eleven_recipes_with_ten_tiers(self):
        self.assertEqual(self.data["maxTier"], 10)
        self.assertEqual(self.data["successRate"], 100)
        self.assertEqual(set(self.recipes), set(RECIPES))
        for key, (item_type, ingredients) in RECIPES.items():
            recipe = self.recipes[key]
            self.assertEqual(recipe["type"], item_type)
            self.assertEqual([x["category"] for x in recipe["ingredients"]], ingredients)
            self.assertEqual([x["count"] for x in recipe["ingredients"]], [1] * len(ingredients))
            self.assertEqual([x["tier"] for x in recipe["outputs"]], list(range(1, 11)))

    def test_outputs_are_non_spirit_standard_items(self):
        seen = set()
        for recipe in self.data["recipes"]:
            for out in recipe["outputs"]:
                item = self.items.get(out["itemId"])
                self.assertIsNotNone(item, out)
                self.assertEqual(item["type"], recipe["type"])
                self.assertFalse(item.get("spiritName"))
                self.assertEqual(item["attack"], out["attack"])
                self.assertEqual(item["defence"], out["defence"])
                self.assertEqual(item["agility"], out["agility"])
                self.assertEqual(item["price"], out["price"])
                self.assertNotIn(out["itemId"], seen)
                seen.add(out["itemId"])

    def test_material_levels_match_catalog_and_recipes(self):
        for recipe in self.data["recipes"]:
            for ing in recipe["ingredients"]:
                group = self.data["materials"].get(ing["category"])
                self.assertIsNotNone(group, ing["category"])
                self.assertEqual([x["level"] for x in group["levels"]], list(range(1, 11)))
                for level in group["levels"]:
                    item = self.items.get(level["itemId"])
                    self.assertIsNotNone(item)
                    self.assertEqual(item["name"], level["name"])
                    self.assertEqual(item["description"], f"{ing['category']}的成分 {level['level']}")
                    self.assertEqual(item["icon"], level["icon"])
                    self.assertEqual(item["price"], level["price"])

    def test_output_names_are_display_names(self):
        for recipe in self.data["recipes"]:
            for out in recipe["outputs"]:
                item = self.items[out["itemId"]]
                self.assertEqual(out["name"], item["displayName"])


if __name__ == "__main__":
    unittest.main()
