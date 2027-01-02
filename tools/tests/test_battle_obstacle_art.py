import unittest

from assetforge import unit_styles
from assetforge.webapp import BrowserApp
from export_static import BATTLE_PROP_TILES, BATTLE_PROP_UNIT_IMAGES


class BattleObstacleArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()

    def test_original_obstacle_sprite_textures_exist_and_are_hd(self):
        for index in BATTLE_PROP_UNIT_IMAGES:
            self.assertTrue(unit_styles.styled_unit_exists(index), index)
            payload = self.app.play_image_png(index, styled=True)
            self.assertTrue(payload and payload[:8] == b"\x89PNG\r\n\x1a\n", index)

    def test_original_water_and_lava_pond_tiles_exist(self):
        self.assertTrue({193, 194, 4208}.issubset(BATTLE_PROP_TILES))
        for tile in BATTLE_PROP_TILES:
            payload = self.app.play_tile_png(tile)
            self.assertTrue(payload and payload[:8] == b"\x89PNG\r\n\x1a\n", tile)

    def test_samgir_battle_layouts_are_true_map_1000_patch_crops(self):
        roots = ((132, 89), (138, 95), (139, 95), (88, 34), (137, 95))
        data = self.app.map_data(1000)
        meta = self.app.play_map(1000)
        offsets = [((u - v) // 2, (u + v) // 2)
                   for v in range(-9, 10) for u in range(-13, 14) if (u - v) % 2 == 0]
        self.assertEqual(len(offsets), 257)
        tree_ids = {11020, 11021, 11022, 11023, 11024, 11025, 11026, 11200, 11201,
                    11035, 11036, 11030, 11031, 11029, 11037, 10018}
        rock_ids = {10019, 10020, 10021}
        water_tiles = {193, 194, 195, 196, 300, 302, 303, 304, 305, 306, 312, 314, 315, 316,
                       317, 318, 324, 326, 327, 328, 329, 330, 331, 336, 338, 339, 340, 341,
                       342, 348, 350, 351, 352, 353, 354, 409, 410, 411, 412}
        all_tids = set()
        local = set(offsets)
        block = self.app._play_block_grid(data)
        inside_multi = outside_multi = 0
        for ve, vs in roots:
            trees = rocks = waters = 0
            for de, ds in offsets:
                e, s = ve + de, vs + ds
                self.assertTrue(0 <= e < data.width and 0 <= s < data.height)
                i = s * data.width + e
                g, o = int(data.ground[i]), int(data.objects[i])
                if g > 99:
                    self.assertIn(str(g), meta["tiles"])
                    all_tids.add(g)
                if o > 99:
                    self.assertIn(str(o), meta["tiles"])
                    all_tids.add(o)
                    if o in tree_ids:
                        trees += 1
                    if o in rock_ids:
                        rocks += 1
                if g in water_tiles:
                    waters += 1
            self.assertGreaterEqual(trees, 1, (ve, vs))
            self.assertGreaterEqual(rocks, 1, (ve, vs))
            self.assertGreaterEqual(waters, 1, (ve, vs))
            covered = set()
            def cover_object(o, le, ls):
                tm = meta["tiles"].get(str(o))
                if not (tm and tm[4] == 1):
                    return
                fw, fd = max(1, tm[6]), max(1, tm[7])
                for yy in range(ls, ls - fd, -1):
                    for xx in range(le, le + fw):
                        if (xx, yy) in local:
                            covered.add((xx, yy))
            for de, ds in offsets:
                me, ms = ve + de, vs + ds
                o = int(data.objects[ms * data.width + me])
                if o > 99:
                    tm = meta["tiles"].get(str(o))
                    cover_object(o, de, ds)
                    if tm and tm[4] == 1 and (tm[6] > 1 or tm[7] > 1):
                        inside_multi += 1
            # Blocking objects anchored just outside the crop may reach into it.
            for le in range(-27, 28):
                for ls in range(-27, 28):
                    if (le, ls) in local:
                        continue
                    me, ms = ve + le, vs + ls
                    if not (0 <= me < data.width and 0 <= ms < data.height):
                        continue
                    o = int(data.objects[ms * data.width + me])
                    if o <= 99:
                        continue
                    tm = meta["tiles"].get(str(o))
                    if not (tm and tm[4] == 1):
                        continue
                    touch = any((xx, yy) in local
                                for yy in range(ls, ls - max(1, tm[7]), -1)
                                for xx in range(le, le + max(1, tm[6])))
                    if touch:
                        cover_object(o, le, ls)
                        if tm[6] > 1 or tm[7] > 1:
                            outside_multi += 1
            ground_blocked = set()
            blocked = set()
            for de, ds in offsets:
                i = (vs + ds) * data.width + ve + de
                if block[i]:
                    blocked.add((de, ds))
                gm = meta["tiles"].get(str(int(data.ground[i])))
                if gm and gm[4] == 1:
                    ground_blocked.add((de, ds))
            self.assertTrue(blocked)
            self.assertFalse(blocked - covered - ground_blocked, (ve, vs, sorted(blocked - covered - ground_blocked)))
        self.assertGreater(inside_multi, 0)
        self.assertGreater(outside_multi, 0)
        # Every texture needed by the crops is a real map1000 tile already
        # covered by that map's exported tile set.
        for tid in all_tids:
            payload = self.app.play_tile_png(tid)
            self.assertTrue(payload and payload[:8] == b"\x89PNG\r\n\x1a\n", tid)

    def test_map100_wild_battle_uses_distant_natural_patches(self):
        roots = {
            "grass": ((415, 414), (370, 453), (585, 345), (432, 517), (81, 516)),
            "sand": ((300, 456), (448, 248), (544, 492), (432, 460), (664, 588)),
        }
        data = self.app.map_data(100)
        meta = self.app.play_map(100)
        block = self.app._play_block_grid(data)
        offsets = [((u - v) // 2, (u + v) // 2)
                   for v in range(-9, 10) for u in range(-13, 14) if (u - v) % 2 == 0]
        local = set(offsets)
        tree_ids = {11020, 11021, 11022, 11023, 11024, 11025, 11026, 11027, 11028, 11029,
                    11030, 11031, 11032, 11033, 11034, 11035, 11036, 11037, 11200, 11201,
                    11202, 11314, 10018}
        rock_ids = {10019, 10020, 10021, 10200, 10201, 10202, 12905, 12906, 12910, 12918}
        natural_ids = (
            {10018, 10019, 10020, 10021, 10200, 10201, 10202}
            | set(range(11000, 11321)) | set(range(11900, 11921))
            | set(range(13000, 13033)) | {13205, 13213, 13224, 13706,
                                          13727, 13731, 13733, 13736, 13739}
            | set(range(13800, 13808)) | set(range(12400, 12425))
            | set(range(12900, 12921)) | set(range(14660, 14704))
        )
        water_tiles = {193, 194, 195, 196, 300, 302, 303, 304, 305, 306, 312, 314, 315, 316,
                       317, 318, 324, 326, 327, 328, 329, 330, 331, 336, 338, 339, 340, 341,
                       342, 348, 350, 351, 352, 353, 354, 409, 410, 411, 412}
        cols5 = [0, -2, 2, -4, 4]
        reserved = [(e, -3) for e in cols5] + [(e, -5) for e in cols5] + [(0, 4), (0, 6)]
        npc_positions = {(n["e"], n["s"]) for n in meta["npcs"]}
        warp_positions = {(w["src_x"], w["src_y"]) for w in meta["warps"]}
        village_warps = [(w["src_x"], w["src_y"]) for w in meta["warps"]
                         if w["dst_map"] in (1000, 2000, 1100, 1300, 1400)]
        self.assertTrue(village_warps)
        for theme, list_roots in roots.items():
            self.assertEqual(len(list_roots), 5)
            for ve, vs in list_roots:
                self.assertEqual(self.app.play_battle_theme(100, ve, vs), theme)
                self.assertGreaterEqual(min(max(abs(ve - vx), abs(vs - vy))
                                            for vx, vy in village_warps), 80, (theme, ve, vs))
                trees = rocks = waters = 0
                for de, ds in offsets:
                    e, s = ve + de, vs + ds
                    self.assertTrue(0 <= e < data.width and 0 <= s < data.height)
                    self.assertNotIn((e, s), npc_positions, (theme, ve, vs))
                    self.assertNotIn((e, s), warp_positions, (theme, ve, vs))
                    i = s * data.width + e
                    g, o = int(data.ground[i]), int(data.objects[i])
                    if g > 99:
                        self.assertIn(str(g), meta["tiles"])
                    if o > 99:
                        self.assertIn(str(o), meta["tiles"])
                        self.assertIn(o, natural_ids, (theme, ve, vs, e, s, o))
                        trees += o in tree_ids
                        rocks += o in rock_ids
                    if self.app.play_battle_theme(100, e, s) == "water":
                        waters += 1
                self.assertGreaterEqual(trees + rocks + (1 if waters else 0), 1, (theme, ve, vs))
                # Keep man-made props and village edges well away from the crop.
                for ee in range(ve - 21, ve + 22):
                    for ss in range(vs - 21, vs + 22):
                        self.assertNotIn((ee, ss), npc_positions, (theme, ve, vs, ee, ss))
                        self.assertNotIn((ee, ss), warp_positions, (theme, ve, vs, ee, ss))
                if theme == "grass":
                    self.assertGreaterEqual(trees, 1, (ve, vs))
                    self.assertGreaterEqual(waters, 1, (ve, vs))
                # Every party/enemy spawn is open and reachable using the real block grid.
                blocked = set()
                for de, ds in offsets:
                    if block[(vs + ds) * data.width + ve + de]:
                        blocked.add((de, ds))
                self.assertFalse(any(p in blocked for p in reserved), (ve, vs))
                seen = {(0, 6)}
                queue = [(0, 6)]
                while queue:
                    de, ds = queue.pop()
                    for x, y in ((de + 1, ds), (de - 1, ds), (de, ds + 1), (de, ds - 1)):
                        if (x, y) in blocked or (x, y) in seen or (x, y) not in local:
                            continue
                        seen.add((x, y))
                        queue.append((x, y))
                self.assertTrue(all(p in seen for p in reserved), (theme, ve, vs))


if __name__ == "__main__":
    unittest.main()
