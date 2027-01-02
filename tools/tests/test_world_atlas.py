import random
import unittest

from assetforge.webapp import BrowserApp


class WorldAtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()
        cls.atlas = cls.app.play_world()
        cls.maps = {int(m["id"]): m for m in cls.atlas["maps"]}

    def test_all_renderable_maps_have_labels_and_regional_metadata(self):
        self.assertEqual(len(self.maps), len(self.app.valid_maps))
        self.assertGreaterEqual(len(self.maps), 700)
        for mid, m in self.maps.items():
            self.assertTrue(m["name"] and m["region"] and m["island"], mid)
            self.assertGreater(m["width"], 0)
            self.assertIn("npc_count", m)
            for w in m["wild"]:
                monster = self.app.data.monsters[w["id"]]
                self.assertEqual(w["anim"], monster.anim_id)
                self.assertGreaterEqual(w["level_min"], 1)
                self.assertGreaterEqual(w["level_max"], w["level_min"])

    def test_regional_wild_pools_are_distinct(self):
        m100, m400, m10001 = self.maps[100], self.maps[400], self.maps[10001]
        names = lambda m: {w["name"] for w in m["wild"]}
        self.assertIn("修宝", names(m100))
        self.assertIn("乌力乌力", names(m400))
        self.assertIn("洛卡伦恩", names(m10001))
        self.assertNotEqual(names(m100), names(m400))
        self.assertNotEqual(names(m400), names(m10001))
        self.assertFalse(names(self.maps[1000]))  # a town has no wild monsters
        self.assertGreaterEqual(self.atlas["summary"]["travelable_maps"], 697)
        for mid, m in self.maps.items():
            if m["travelable"]:
                sp = self.app.town_spawn(mid)
                self.assertTrue(self.app._play_walkable(self.app.map_data(mid), sp["e"], sp["s"]), mid)

    def test_correct_group_expansion(self):
        # zone 21 points at group 1230 (not a monster id) plus real groups.
        zone = next(z for z in self.app.data.encounters if z.id == 21)
        self.assertIn(88, zone.group_ids)
        self.assertIn(119, zone.enemies)
        self.assertNotIn(1230, zone.enemies)
        self.assertTrue(all(x in self.app.data.monsters for x in zone.enemies))
        self.assertGreater(len(self.app.data.groups), 700)

    def test_encounters_use_original_zone_rectangles_not_a_region_wide_pool(self):
        random.seed(7)
        data = self.app.play_encounter(100, 250, 160, 1)
        self.assertIsNotNone(data)
        self.assertEqual(data["zone"]["id"], 49)
        self.assertTrue({e["id"] for e in data["enemies"]}
                        <= {m.id for m in self.app.game.monsters()})
        self.assertTrue(all(e["level_min"] <= e["level"] <= e["level_max"] for e in data["enemies"]))
        # These cells are not in any game-content encounter rectangle, and
        # map1000 has no wild table at all.
        self.assertIsNone(self.app.play_encounter(200, 30, 30, 1))
        self.assertIsNone(self.app.play_encounter(1000, 30, 30, 1))

    def test_portal_markers_and_scripted_guards(self):
        # play_map materialises the visible portal flag from original warp NPCs
        self.assertTrue(any(n.get("portal") for n in self.app.play_map(100)["npcs"]))
        warpmen = [n for n in self.app.data.npcs if (n.enemy_file or "").startswith("npcgen_warpman")]
        resolved = [(n, self.app.play_npc(n.floor, n.x, n.y) or {}) for n in warpmen]
        self.assertGreaterEqual(sum(1 for _n, d in resolved if d.get("warp")), 7)

    def test_multi_block_npc_scripts_and_samgir_meat_shop(self):
        # shop_m.create has one NPCCREATE header and dozens of `{...}` blocks.
        # The old parser stopped after the first closing brace.
        self.assertGreater(len(self.app.data.npcs), 4000)
        meat = next(n for n in self.app.data.npcs if n.floor == 1004 and (n.x, n.y) == (17, 13))
        self.assertIn("肉店", meat.name)
        self.assertIn("ss_1004_17_13", meat.enemy_file or "")
        m = self.app.play_map(1004)
        self.assertEqual(m["name"], "肉店")
        shop = next(n for n in m["npcs"] if n["e"] == 17 and n["s"] == 13)
        self.assertEqual(shop["kind"], "shop")
        self.assertTrue(any(n["graphic"] == 16054 for n in m["npcs"]))
        # The village now exposes its complete population, not only the first
        # block of each create file.
        self.assertGreater(len(self.app.play_map(1000)["npcs"]), 50)
        self.assertGreater(len(self.app.play_map(1003)["npcs"]), 5)

    def test_legacy_static_npcs_resolve_by_map_image_id(self):
        # Raw scripts use graphicname=16017 etc.  Those are ADRN map image ids,
        # not ADRN array indexes (index 16017 belongs to the player animation).
        graphics = [16017, 16065, 16209, 16027, 16039, 16205, 16003, 16047, 16066, 16033]
        images = []
        for gid in graphics:
            got = self.app.play_graphic(gid)
            self.assertIsNotNone(got, gid)
            self.assertEqual(got["image"], self.app.cat.adrn.by_map_id[gid])
            images.append(got["image"])
        self.assertGreaterEqual(len(set(images)), 9)
        self.assertFalse(any(x in {16289, 16290, 16291, 16292, 16293, 16294, 16295} for x in images))

    def test_animated_mammoth_buses_use_original_facing_and_direction_frame(self):
        # v8.56: the elephant buses (graphic 100355) are animated NPCs.  The
        # original dir in chatroom/bus.create must reach their idle frame; they
        # must not all fall back to direction 0 (the old down-facing default).
        bus200 = [n for n in self.app.play_map(200)["npcs"]
                  if n.get("graphic") == 100355 and abs(n["e"] - 566) <= 2]
        self.assertGreaterEqual(len(bus200), 2)
        self.assertTrue(all(n.get("dir") == 6 for n in bus200))
        # The map's other mammoth station at (311,602) faces dir4; directions
        # are per-NPC, not a single global constant for the graphic.
        other = next(n for n in self.app.play_map(200)["npcs"] if n.get("e") == 311 and n.get("s") == 602)
        self.assertEqual(other.get("graphic"), 100355)
        self.assertEqual(other.get("dir"), 4)
        bus100 = [n for n in self.app.play_map(100)["npcs"] if n.get("graphic") == 100355]
        self.assertTrue(any(n.get("dir") == 4 for n in bus100))
        down = self.app.play_graphic(100355, 0)
        right = self.app.play_graphic(100355, 6)
        self.assertIsNotNone(down)
        self.assertIsNotNone(right)
        self.assertNotEqual(down["image"], right["image"])
        anc = next(a for a in self.app.cat.sprite.anims[100355] if a.direction == 6 and a.action == 0)
        expected = next(fid for fid in anc.frames if fid != 0xFFFFFFFF)
        self.assertEqual(right["image"], expected)


if __name__ == "__main__":
    unittest.main()
