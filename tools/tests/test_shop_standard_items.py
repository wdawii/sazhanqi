import tempfile
import unittest
from pathlib import Path

from assetforge.server.tables import (
    Item,
    NpcSpawn,
    _collect_shop_equipment_ids,
    _decorate_standard_item,
    _strip_charm_text,
    _standard_tier_for_level,
    _synthetic_base_tier,
    is_hidden_spirit_equipment,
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

    def test_armor_mapping_cleans_description_and_keeps_spirit_fields(self):
        helm = item(810, "普通普通的兜", "防 +4", 0, 4, 0, 6, 10)
        self.assertTrue(standardize_shop_item(helm))
        self.assertEqual((helm.attack, helm.defence, helm.agility), (0, 4, -1))

        elemental = item(841, "美鲁菲Lv1兜5", "防 +8 敏 -3                 净化精灵(毒) Lv1", 0, 8, -3, 6, 25)
        self.assertTrue(standardize_shop_item(elemental))
        self.assertEqual((elemental.attack, elemental.defence, elemental.agility), (0, 9, -3))
        self.assertEqual(elemental.display_name, "美鲁菲之兜五")
        self.assertEqual(elemental.description, "防 +9 敏 -3")
        self.assertNotIn("净化", elemental.description)
        self.assertEqual((elemental.spirit_name, elemental.spirit_level), ("净化(毒)", 1))

        cap = item(912, "爱鲁菲Lv2帽子2", "防 +1                       净化精灵(石化) Lv2", 0, 1, 0, 6, 10)
        self.assertTrue(standardize_shop_item(cap))
        self.assertEqual((cap.attack, cap.defence, cap.agility), (0, 2, 0))
        self.assertEqual(cap.display_name, "爱鲁菲之帽二")
        self.assertEqual((cap.spirit_name, cap.spirit_level), ("净化(石化)", 2))

    def test_spirit_weapons_and_armor_are_visible_but_accessories_remain_hidden(self):
        spirit = item(841, "美鲁菲Lv1兜5", "防 +9 敏 -3                 净化精灵(毒) Lv1", 0, 9, -3, 6, 25)
        self.assertTrue(is_spirit_equipment(spirit))
        self.assertFalse(is_hidden_spirit_equipment(spirit))
        sword = item(4, "莱伊卡Lv1斧头", "攻 +5 防 -2 敏 -2 酒的精灵 Lv1", 5, -2, -2, 1, 0)
        self.assertTrue(is_spirit_equipment(sword))
        self.assertFalse(is_hidden_spirit_equipment(sword))
        accessory = item(1250, "阿萨Lv1贝铃", "魅 +1 大地的精灵 Lv1", 0, 0, 0, 9, 0)
        self.assertTrue(is_spirit_equipment(accessory))
        self.assertTrue(is_hidden_spirit_equipment(accessory))
        plain = item(810, "普通普通的兜", "防 +4", 0, 4, -1, 6, 10)
        self.assertFalse(is_spirit_equipment(plain))
        self.assertFalse(is_hidden_spirit_equipment(plain))
        potion = item(1500, "耐久力回复药", "耐久力100前后回复", 0, 0, 0, 20, 0)
        self.assertFalse(is_spirit_equipment(potion))

    def test_original_shop_hand_rings_map_to_10_tier_branches(self):
        cases = [
            ("黄色双重手环", 1000, "攻 +1 防 +1 敏 -1 魅 +1", 1, 1, 0, 0),
            ("青色双重手环", 1000, "攻 -1 防 +1 敏 +1 魅 +1", 1, 0, 0, 1),
            ("皮的手环(绿)", 5000, "攻 -2 防 +2 敏 +2 魅 +1", 1, 0, 1, 0),
            ("红玉的手环", 10000, "攻 +2 防 +2 敏 -2 魅 +1", 2, 4, 0, 0),
            ("碧玉的手环", 10000, "攻 +3 防 -3 敏 +3 魅 +2", 2, 0, 4, 0),
            ("苍玉的手环", 10000, "攻 -3 防 +3 敏 +3 魅 +2", 2, 0, 0, 4),
            ("牙的手环(绿)", 30000, "攻 +5 防 -5 敏 +5 魅 +3", 3, 0, 7, 0),
            ("牙的手环(青)", 30000, "攻 -5 防 +5 敏 +5 魅 +3", 3, 0, 0, 7),
        ]
        for name, price, desc, expected_tier, a, d, g in cases:
            ring = item(0, name, desc, 0, 0, 0, 8, 0, price=price)
            self.assertTrue(standardize_shop_item(ring), name)
            self.assertEqual((ring.attack, ring.defence, ring.agility), (a, d, g), name)
            self.assertNotIn("魅", ring.description, name)

    def test_charm_text_is_removed_from_synthetic_rings(self):
        self.assertEqual(_strip_charm_text("攻+1? 防0? 敏0? 魅+1?"), "攻+1? 防0? 敏0?")
        self.assertEqual(_strip_charm_text("攻击 -1 防御 +1 魅力 +1     滋润的精灵 Lv3"), "攻击 -1 防御 +1     滋润的精灵 Lv3")

    def test_other_accessories_and_non_equipment_are_not_mapped(self):
        necklace = item(1250, "阿萨Lv1贝铃", "魅 +1 大地的精灵 Lv1", 0, 0, 0, 9, 0)
        self.assertFalse(standardize_shop_item(necklace))
        self.assertEqual((necklace.attack, necklace.defence, necklace.agility), (0, 0, 0))

        potion = item(1500, "耐久力回复药", "耐久力100前后回复", 0, 0, 0, 20, 0)
        self.assertFalse(standardize_shop_item(potion))

    def test_display_names_use_base_tier_and_keep_spirit_out_of_the_name(self):
        axe = item(61, "贝诺美斯Lv4斧头", "攻 +35 防 -11 敏 -11 猛毒的精灵 Lv4", 35, -11, -11, 1, 35)
        self.assertTrue(standardize_shop_item(axe))
        self.assertEqual(axe.display_name, "贝诺美斯之斧七")
        self.assertEqual(axe.description, "攻 +35 防 -11 敏 -11")
        self.assertEqual((axe.spirit_name, axe.spirit_level), ("猛毒", 4))

        armor = item(1002, "芙雷雅Lv1铠1", "防 +3 敏 -2 滋润的精灵 Lv1", 0, 3, -2, 6, 0)
        self.assertTrue(standardize_shop_item(armor))
        self.assertEqual(armor.display_name, "芙蕾雅之铠一")
        self.assertEqual((armor.spirit_name, armor.spirit_level), ("滋润", 1))

        ring = item(0, "黄色双重手环", "攻 +1 防 +1 敏 -1 魅 +1", 0, 0, 0, 8, 0, price=1000)
        self.assertTrue(standardize_shop_item(ring))
        self.assertEqual(ring.display_name, "黄色双重手环一")
        self.assertEqual(ring.description, "攻 +1 防 0 敏 0")

        synthetic = item(3001, "合成斧头1", "攻+5? 防-2? 敏-2? 猛毒的精灵 Lv1", 5, -2, -2, 1, 0)
        self.assertEqual(_synthetic_base_tier(synthetic), 1)
        _decorate_standard_item(synthetic, 1, synthetic=True)
        self.assertEqual(synthetic.display_name, "合成斧头一")
        self.assertEqual(synthetic.description, "攻 +5 防 -2 敏 -2")
        self.assertEqual((synthetic.spirit_name, synthetic.spirit_level), ("猛毒", 1))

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
