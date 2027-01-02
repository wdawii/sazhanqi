import io
import unittest

import numpy as np
from PIL import Image

from assetforge.unit_styles import styled_unit_count
from assetforge.webapp import BrowserApp


@unittest.skipUnless(styled_unit_count() >= 285290,
                     "local all-texture HD cache is not installed")
class WorldTextureHDTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()

    def test_all_original_adrn_records_have_hd_cache(self):
        from assetforge.unit_styles import styled_unit_count, unit_style_dir
        n = len(self.app.cat.adrn)
        self.assertEqual(n, 285290)
        self.assertEqual(styled_unit_count(), n)
        out = unit_style_dir()
        # Malformed-height records still decode to their real 4x1 bitmap.
        with Image.open(out / "8614.png") as im:
            self.assertEqual(im.size, (16, 4))
        with Image.open(out / "119172.png") as im:
            self.assertEqual(im.size, (384, 448))

    def test_world_tile_is_hd_downsampled_to_original_logical_size(self):
        tid = 12619  # four-block stone rail used by the bus stops
        idx = self.app.cat.adrn.by_map_id[tid]
        rec = self.app.cat.adrn[idx]
        png = self.app.play_tile_png(tid)
        original = self.app.play_image_png(idx)
        self.assertNotEqual(png, original)
        with Image.open(io.BytesIO(png)) as im:
            self.assertEqual(im.size, (rec.w, rec.h))
            self.assertEqual(im.mode, "RGBA")
            # v8.77: color HD only; the original hard alpha silhouette is
            # restored exactly so adjacent ground tiles never show seams.
            self.assertTrue(np.array_equal(np.asarray(im)[..., 3], self.app.cat.rgba(idx)[..., 3]))
        meta = self.app.play_map(100)["tiles"][str(tid)]
        self.assertEqual(meta[:4], [rec.ox, rec.oy, rec.w, rec.h])
        self.assertEqual(meta[9], "soft-focus")

    def test_static_npcs_and_items_use_styled_catalog(self):
        guide = self.app.play_graphic(16027)
        self.assertEqual(guide.get("unitStyle"), "soft-focus")
        self.assertTrue(self.app.play_image_png(guide["image"], styled=True))
        # 2080 = 小斧头 icon; served as 4x RGBA, CSS/canvas supplies logical size.
        item = self.app.play_item_png(2080)
        with Image.open(io.BytesIO(item)) as im:
            self.assertEqual(im.size, (176, 164))
        mammoth = self.app.play_graphic(100355, 7)
        self.assertEqual((mammoth["w"], mammoth["h"], mammoth.get("unitStyle")), (96, 112, "soft-focus"))


if __name__ == "__main__":
    unittest.main()
