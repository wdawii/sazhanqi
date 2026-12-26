import tempfile
import unittest
from pathlib import Path

from assetforge.server.tables import (
    Item,
    NpcSpawn,
    _collect_shop_equipment_ids,
    _standard_tier_for_level,
    is_spirit_equipment,
    standardize_shop_item,
)


def item(iid, name, description, attack, defence, agility, item_type, level, price=100):
    return Item(
        id=iid, name=name, description=description, icon=None, price=price,
        attack=attack, defence=defence, agility=agility, type=item_type, level=level,
    )


class ShopStandardItemTests(unittest.TestCase):
    def test_original_weapon_maps_to_standard_tier(self):
        it = item(0, "小斧头", "攻 +9 防 -3 敏 -3", 9, -3, -3, 1, 0)
        self.assertTrue(standardize_shop_item(it))
        self.assertEqual((it.attack, it.defence, it.agility), (5, -2, -2))
        self.assertEqual(it.description, "攻 +5 防 -2 敏 -2")

        big = item(40, "大的斧头", "攻 +32 防 -11 敏 -11", 32, -11, -11, 1, 25)
        self.assertTrue(standardize_shop_item(big))
        self.assertEqual((big.attack, big.defence, big.agility), (25, -8, -8))

        high = item(80, "加加的斧头", "攻 +54 防 -18 敏 -18", 54, -18, -18, 1, 50, price=41600)
        self.assertTrue(standardize_shop_item(high))
        self.assertEqual((high.attack, high.defence, high.agility), (45, -14, -14))

    def test_armor_category_and_element_text_are_kept(self):
        helm = item(810, "普通普通的兜", "防 +4", 0, 4, 0, 6, 10)
        self.assertTrue(standardize_shop_item(helm))
        self.assertEqual((helm.attack, helm.defence, helm.agility), (0, 4, -1))

        elemental = item(841, "美鲁菲Lv1兜5", "防 +8 敏 -3                 净化精灵(毒) Lv1", 0, 8, -3, 6, 25)
        self.assertTrue(standardize_shop_item(elemental))
        self.assertEqual((elemental.attack, elemental.defence, elemental.agility), (0, 9, -3))
        self.assertIn("净化精灵(毒) Lv1", elemental.description)

        cap = item(912, "爱鲁菲Lv2帽子2", "防 +1                       净化精灵(石化) Lv2", 0, 1, 0, 6, 10)
        self.assertTrue(standardize_shop_item(cap))
        self.assertEqual((cap.attack, cap.defence, cap.agility), (0, 2, 0))

    def test_spirit_equipment_is_hidden_from_shops(self):
        spirit = item(841, "美鲁菲Lv1兜5", "防 +9 敏 -3                 净化精灵(毒) Lv1", 0, 9, -3, 6, 25)
        self.assertTrue(is_spirit_equipment(spirit))
        plain = item(810, "普通普通的兜", "防 +4", 0, 4, -1, 6, 10)
        self.assertFalse(is_spirit_equipment(plain))
        potion = item(1500, "耐久力回复药", "耐久力100前后回复", 0, 0, 0, 20, 0)
        self.assertFalse(is_spirit_equipment(potion))

    def test_accessories_and_non_equipment_are_not_mapped(self):
        ring = item(1202, "青色双重手环", "攻 -1 防 +1 敏 +1 魅 +1", -1, 1, 1, 8, 0)
        self.assertFalse(standardize_shop_item(ring))
        self.assertEqual((ring.attack, ring.defence, ring.agility), (-1, 1, 1))
        self.assertEqual(ring.description, "攻 -1 防 +1 敏 +1 魅 +1")

        potion = item(1500, "耐久力回复药", "耐久力100前后回复", 0, 0, 0, 20, 0)
        self.assertFalse(standardize_shop_item(potion))

    def test_tier_level_table(self):
        self.assertEqual([_standard_tier_for_level(x) for x in (0, 10, 15, 20, 25, 110)], [1, 2, 3, 4, 5, 20])

    def test_collects_item_ids_from_shop_scripts(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "npc").mkdir()
            (root / "npc" / "shop.create").write_text("itemlist: 0,4,10-12\n", encoding="utf-8")
            npc = NpcSpawn(
                source="shop.create", floor=1000, x=1, y=2, graphic=None, name="商店",
                enemy_file="npcgen_shop|file:shop.create", raw={},
            )
            self.assertEqual(_collect_shop_equipment_ids([npc], root), {0, 4, 10, 11, 12})


if __name__ == "__main__":
    unittest.main()
