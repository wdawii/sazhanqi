import random
import unittest
from collections import Counter

from assetforge import config
from assetforge.webapp import BrowserApp


class GameContentWildEncounterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()
        cls.db = cls.app.game
        cls.gallery = {row.id for row in cls.db.monsters()}

    @classmethod
    def tearDownClass(cls):
        cls.app.close()

    def test_encounter_rows_come_from_the_game_content_database(self):
        self.assertEqual(len(self.gallery), 140)
        self.assertEqual(len(self.db.encounter_zones()), 42)
        self.assertEqual(self.db.client_summary()["counts"]["encounter_groups"], 48)
        self.assertFalse((config.BUILD_ROOT / "sprite-extras").exists())
        zones = {z["id"] for z in self.db.encounter_zones()}
        # 8.0 groups were filtered out, but the opensa-web 2.5 Samgir outskirts
        # are restored with renderable 2.5 species.
        self.assertTrue({21, 22, 23, 24, 25, 26, 27, 40, 65}.issubset(zones))
        for monster_id in self.gallery:
            row = self.db.monster(monster_id)
            self.assertIn(row.anim_id, self.app.cat.sprite.anims)
        self.assertEqual(
            self.db._one("SELECT COUNT(*) AS n FROM encounter_group_members gm "
                         "LEFT JOIN monsters m ON m.id=gm.monster_id WHERE m.id IS NULL")["n"], 0)
        self.assertEqual(
            self.db._one("SELECT COUNT(*) AS n FROM monsters WHERE id IN (126,128)")["n"], 0)
        self.assertEqual(
            self.db._one("SELECT COUNT(*) AS n FROM encounter_groups "
                         "WHERE appear_item!=-1")["n"], 0)

    def test_zone_selection_is_from_the_game_content_db(self):
        self.assertEqual(self.app._play_wild_zone(100, 525, 310).id, 44)
        self.assertEqual(self.app._play_wild_zone(100, 250, 160).id, 49)
        self.assertEqual(self.app._play_wild_zone(10003, 25, 25).id, 75)
        self.assertEqual(self.app._play_wild_zone(100, 706, 488).id, 21)
        self.assertEqual(self.app._play_wild_zone(100, 565, 482).id, 24)
        self.assertEqual(self.app._play_wild_zone(100, 606, 561).id, 65)
        self.assertIsNone(self.app._play_wild_zone(200, 450, 400))
        self.assertTrue(self.app._map_has_wild_encounter(100))
        self.assertFalse(self.app._map_has_wild_encounter(1000))

    def test_game_content_rejects_8_0_animals_but_has_2_5_outskirts(self):
        for mid in (119, 122, 126, 128):
            self.assertNotIn(mid, self.gallery)
            self.assertIsNone(self.app._wild_visual_anim(mid))
            self.assertIsNone(self.app.monster(mid))
        west = self.app.play_encounter(100, 565, 482, 1)
        gate = self.app.play_encounter(100, 706, 488, 1)
        self.assertIsNotNone(west)
        self.assertIsNotNone(gate)
        self.assertTrue({e["id"] for e in west["enemies"]} <= self.gallery)
        self.assertTrue({e["id"] for e in gate["enemies"]} <= self.gallery)
        self.assertFalse({e["id"] for e in west["enemies"]} & {119, 122, 126, 128})
        self.assertIsNone(self.app.play_test_encounter("126,128", 1))
        listed = self.app.monsters("", 0, 500)
        self.assertEqual(listed["total"], 140)
        self.assertTrue(all(item["id"] in self.gallery for item in listed["items"]))
        # 261玛恩摩 is an ordinary 2.5 family-gallery pet, not an 8.0 import.
        self.assertIn(261, self.gallery)
        self.assertEqual([e["id"] for e in self.app.play_test_encounter("251,261", 1)["enemies"]],
                         [251, 261])

    def test_map100_uses_the_all_monster_pool_near_player_level(self):
        random.seed(20261228)
        self.assertEqual(
            self.db._one("SELECT COUNT(*) AS n FROM encounter_group_members "
                         "WHERE group_id=6001")["n"], 140)
        gate = self.app.play_encounter(100, 706, 488, 1)
        self.assertEqual(gate["zone"]["id"], 21)
        self.assertEqual(gate["wildRule"]["group_id"], 6001)
        self.assertLessEqual(len(gate["enemies"]), 2)
        for e in gate["enemies"]:
            self.assertIn(e["id"], self.gallery)
            self.assertEqual((e["level_min"], e["level_max"]), (1, 2))
            self.assertIn(e["level"], (1, 2))
        west_species, west_groups = set(), set()
        for _ in range(200):
            data = self.app.play_encounter(100, 565, 482, 1)
            self.assertEqual(data["zone"]["id"], 24)
            self.assertEqual(data["wildRule"]["group_id"], 6001)
            west_groups.add(data["wildRule"]["group_id"])
            self.assertLessEqual(len(data["enemies"]), 4)
            for e in data["enemies"]:
                west_species.add(e["id"])
                self.assertIn(e["id"], self.gallery)
                self.assertEqual((e["level_min"], e["level_max"]), (1, 2))
                self.assertIn(e["level"], (1, 2))
        self.assertGreater(len(west_species), 50)
        self.assertEqual(west_groups, {6001})

    def test_zone49_uses_the_all_monster_pool_near_player_level(self):
        random.seed(20261227)
        zone = self.db.encounter_zone(100, 250, 160)
        self.assertEqual(zone["id"], 49)
        self.assertEqual(zone["level_mode"], "near_player")
        groups = Counter()
        ids = set()
        for _ in range(700):
            data = self.app.play_encounter(100, 250, 160, 1)
            self.assertIsNotNone(data)
            self.assertEqual(data["zone"]["id"], 49)
            gid = data["wildRule"]["group_id"]
            groups[gid] += 1
            self.assertEqual(gid, 6001)
            self.assertGreaterEqual(len(data["enemies"]), 1)
            self.assertLessEqual(len(data["enemies"]), zone["max_enemies"])
            for e in data["enemies"]:
                ids.add(e["id"])
                self.assertIn(e["id"], self.gallery)
                self.assertEqual((e["level_min"], e["level_max"]), (1, 2))
                self.assertIn(e["level"], (1, 2))
                self.assertEqual(e["hp"], e["max_hp"])
        self.assertEqual(set(groups), {6001})
        self.assertEqual(ids, self.gallery)

    def test_zone383_mixed_group_can_spawn_many_approved_enemies(self):
        random.seed(43)
        seen = set()
        counts = []
        mixed = False
        for _ in range(300):
            d = self.app.play_encounter(400, 50, 50, 1)
            self.assertIsNotNone(d)
            self.assertEqual(d["zone"]["id"], 383)
            self.assertIn(d["wildRule"]["group_id"], {523, 524, 525, 526, 527})
            self.assertLessEqual(len(d["enemies"]), d["zone"]["max_enemies"])
            ids = [e["id"] for e in d["enemies"]]
            self.assertTrue(set(ids) <= {1061, 1062, 1063, 1064})
            self.assertTrue(set(ids) <= self.gallery)
            mixed = mixed or len(set(ids)) > 1
            counts.append(len(ids))
            seen.update(ids)
        self.assertEqual(seen, {1061, 1062, 1063, 1064})
        self.assertGreater(max(counts), 3)
        self.assertTrue(mixed)

    def test_drops_shops_and_items_only_expose_db_rows(self):
        drops = self.db.blob("monster_drops")
        self.assertEqual(drops["monsterCount"], 95)
        self.assertTrue({int(k) for k in drops["monsters"]} <= self.gallery)
        material_names = {c["name"] for c in self.db.blob("materials")["categories"]}
        self.assertEqual(len(material_names), 14)
        for names in drops["monsters"].values():
            self.assertTrue(set(names) <= material_names)
        shop = self.app.play_npc(1002, 18, 15)
        self.assertEqual(shop["kind"], "shop")
        self.assertTrue(all(i["id"] in self.app._game_item_ids for i in shop["shop"]))
        self.assertEqual(len(self.app.play_weapon_shop()), 140)
        self.assertTrue(all(i["id"] in self.app._game_item_ids
                            for i in self.app.play_weapon_shop()))
        outside = next(iter(set(self.app.data.items) - self.app._game_item_ids))
        self.assertEqual(self.app.play_items([outside]), [])
        material_id = self.db.blob("materials")["categories"][0]["levels"][0]["itemId"]
        payload = self.app.play_items([0, 2080, int(material_id)])
        self.assertEqual([i["id"] for i in payload], [0, 2080, int(material_id)])


if __name__ == "__main__":
    unittest.main()
