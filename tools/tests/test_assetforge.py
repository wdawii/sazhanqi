"""Golden-sample tests for the client decoders and server importers."""
from __future__ import annotations

import unittest

from assetforge import config
from assetforge.formats.client import (
    AdrnArchive,
    ClientCatalog,
    SpriteArchive,
    load_map,
    load_palette,
    rle_decode,
)
from assetforge.render import render_anim_strip, render_map_region
from assetforge.server.tables import load_server_data


class PaletteTests(unittest.TestCase):
    def test_size_and_system_colours(self):
        pal = load_palette(config.PAL_DIR / "Palet_1.sap")
        self.assertEqual(pal.shape, (256, 3))
        self.assertEqual(tuple(pal[1]), (0x80, 0x00, 0x00))
        self.assertEqual(tuple(pal[0]), (0, 0, 0))
        self.assertEqual(tuple(pal[255]), (0xFF, 0xFF, 0xFF))


class RleTests(unittest.TestCase):
    def test_literal_and_fill(self):
        # 4 literal pixels then 3 transparent then 2 pixels of 0x3A
        data = bytes([0x04, 1, 2, 3, 4, 0xC3, 0x82, 0x3A])
        out, used = rle_decode(data, 3, 3)
        self.assertEqual(out, bytes([1, 2, 3, 4, 0, 0, 0, 0x3A, 0x3A]))
        self.assertEqual(used, len(data))

    def test_fill_colour_comes_first(self):
        # 0x90 <colour=0x3A> <len=0x02> => 2 pixels of 0x3A
        out, _ = rle_decode(bytes([0x90, 0x3A, 0x02]), 1, 2)
        self.assertEqual(out, bytes([0x3A, 0x3A]))


class ImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adrn = AdrnArchive(config.ADRN)
        cls.cat = ClientCatalog()

    @classmethod
    def tearDownClass(cls):
        cls.cat.close()

    def test_record_count(self):
        self.assertEqual(len(self.adrn), 285_290)

    def test_record_one(self):
        rec = self.adrn[1]
        self.assertEqual((rec.w, rec.h), (64, 47))
        self.assertEqual((rec.offset, rec.size), (18, 416))
        self.assertEqual((rec.ox, rec.oy), (-32, -24))

    def test_decode_sample(self):
        w, h, _v, data = self.cat.indices(1)
        self.assertEqual((w, h, len(data)), (64, 47, 64 * 47))

    def test_transparent_image(self):
        w, h, _v, data = self.cat.indices(0)
        self.assertEqual((w, h), (64, 48))
        self.assertEqual(set(data), {0})


class SpriteTests(unittest.TestCase):
    def test_animation_sample(self):
        sprite = SpriteArchive(config.SPR, config.SPR_ADRN)
        self.assertEqual(sprite.record_count, 981)
        self.assertEqual(len(sprite), 975)  # six index records reuse an earlier id
        anim = sprite.get(100000)
        self.assertIsNotNone(anim)
        self.assertEqual(len(anim), 104)
        first = anim[0]
        self.assertEqual((first.direction, first.action, first.time_ms, len(first.frames)), (0, 0, 1000, 12))


class MapTests(unittest.TestCase):
    def test_samgir(self):
        data = load_map(config.MAP_DIR, 1000)
        self.assertIsNotNone(data)
        self.assertEqual((data.width, data.height), (160, 160))
        self.assertEqual(len(data.ground), 160 * 160)
        self.assertGreater(sum(1 for x in data.ground if x), 0)


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_server_data()

    def test_counts(self):
        self.assertEqual(len(self.data.monsters), 952)
        # Element-suffixed equipment is intentionally removed from the
        # standardized data set; keep a broad guard for the remaining items.
        self.assertGreater(len(self.data.items), 5000)
        self.assertEqual(len(self.data.skills), 181)

    def test_first_monster(self):
        m = self.data.monsters[1]
        self.assertEqual(m.name, "乌力")
        self.assertEqual(m.anim_id, 100250)

    def test_first_item(self):
        it = self.data.items[0]
        self.assertEqual(it.name, "小斧头")
        self.assertEqual(it.icon, 20033)

    def test_encounters_and_npcs(self):
        self.assertGreater(len(self.data.encounters), 600)
        self.assertGreater(len(self.data.npcs), 150)
        self.assertGreater(len(self.data.warps), 1000)

    def test_all_monster_anims_exist(self):
        # Monster.anim_id now keeps the original 101xxx ids too.  Resolve them
        # through the same base+8.0 supplemented catalog the game uses.
        catalog = ClientCatalog()
        try:
            missing = [m.id for m in self.data.monsters.values()
                       if m.anim_id and m.anim_id not in catalog.sprite.anims]
            self.assertEqual(missing, [])
        finally:
            catalog.close()


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = ClientCatalog()

    @classmethod
    def tearDownClass(cls):
        cls.cat.close()

    def test_map_region(self):
        data = load_map(config.MAP_DIR, 1000)
        img = render_map_region(self.cat, data, 40, 60, 12, 10, scale=1)
        self.assertGreater(img.width, 100)
        self.assertGreater(img.height, 100)

    def test_anim_strip(self):
        img = render_anim_strip(self.cat, 100000, 0, 0, scale=1)
        self.assertIsNotNone(img)
        self.assertGreater(img.width, 100)


if __name__ == "__main__":
    unittest.main()
