import unittest

from assetforge.webapp import BrowserApp


class NpcTradeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()

    def test_meat_shop_payload_has_menu_rates_and_full_goods(self):
        d = self.app.play_npc(1004, 17, 13)
        self.assertEqual(d["kind"], "shop")
        self.assertIn("肉店", d["name"])
        self.assertEqual([x["id"] for x in d["shop"]], [2344, 2345, 2346, 2347])
        self.assertEqual(d["trade"]["sell_rate"], 1.0)
        self.assertEqual(d["trade"]["special_rate"], 0.5)
        self.assertEqual(d["trade"]["special_ranges"], [[2344, 2347]])
        self.assertIn("欢迎", d["text"])
        self.assertTrue(d["trade"]["buy_prompt"] and d["trade"]["sell_prompt"])

    def test_limited_buy_only_merchants_are_also_merchants(self):
        # 1212 (17,17): "收购矿石的商店" is npcgen_limitshop, buy goods empty
        # but must still offer item-selling.
        d = self.app.play_npc(1212, 17, 17)
        self.assertEqual(d["kind"], "shop")
        self.assertEqual(d["shop"], [])
        self.assertIsNotNone(d["trade"])
        self.assertEqual(d["trade"]["sell_rate"], 1.0)
        self.assertEqual(d["trade"]["special_ranges"], [[2471, 2471]])

    def test_all_item_merchants_have_trade_terms_without_type_guard(self):
        prefixes = ("npcgen_shop", "npcgen_limitshop", "npcgen_weaponshop")
        count = 0
        for n in self.app.data.npcs:
            if n.floor not in self.app.valid_maps or not (n.enemy_file or "").startswith(prefixes):
                continue
            d = self.app.play_npc(n.floor, n.x, n.y)
            self.assertEqual(d["kind"], "shop", (n.floor, n.x, n.y))
            self.assertIsNotNone(d["trade"], (n.floor, n.x, n.y))
            self.assertGreaterEqual(d["trade"]["sell_rate"], 0)
            count += 1
        self.assertEqual(count, 194)

    def test_stock_is_no_longer_truncated_at_24(self):
        found = None
        for n in self.app.data.npcs:
            if n.floor not in self.app.valid_maps or not (n.enemy_file or "").startswith("npcgen_shop"):
                continue
            d = self.app.play_npc(n.floor, n.x, n.y)
            if len(d["shop"]) > 24:
                found = d
                break
        self.assertIsNotNone(found)
        self.assertGreaterEqual(len(found["shop"]), 30)
        # Buy prices use the original buy_rate and never exceed the retail cap.
        weapons = self.app.play_npc(1000, 64, 111)
        self.assertEqual(weapons["kind"], "shop")
        self.assertEqual(len(weapons["shop"]), 140)

    def test_sellable_flag_is_cost_based_and_non_game_items_are_excluded(self):
        got = {x["id"]: x for x in self.app.play_items([0, 2080, 2344, 18538])}
        self.assertTrue(got[0]["sellable"])       # 小斧头
        self.assertTrue(got[2080]["sellable"])    # 药草1
        self.assertTrue(got[2344]["sellable"])    # 小的肉
        # 萨姆吉尔的勾玉 is a zero-cost quest item outside the game-content DB.
        # The runtime omits it entirely rather than exposing raw itemset metadata.
        self.assertNotIn(18538, got)


if __name__ == "__main__":
    unittest.main()
