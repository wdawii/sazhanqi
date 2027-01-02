"""Invariant tests for the shape-safe palette grade."""
from __future__ import annotations

import unittest

import numpy as np

from assetforge import config
from assetforge.formats.client import ClientCatalog, load_palette, palette_names
from assetforge.palette_grade import (
    VARIANT_PARAMS,
    apply_palette_grade,
    grade_palette,
    grade_report,
    linear_to_oklab,
    srgb_to_linear,
)


class PaletteGradeTests(unittest.TestCase):
    def test_all_shipped_palettes_stay_true_palettes(self):
        names = palette_names()
        self.assertEqual(len(names), 16)
        for name in names:
            src = load_palette(config.PAL_DIR / name)
            dst = grade_palette(src, "balanced")
            rep = grade_report(src, dst)
            self.assertTrue(rep["duplicates_consistent"], name)
            self.assertTrue(rep["no_new_merges"], name)
            self.assertEqual(rep["unique_src"], rep["unique_dst"], name)
            self.assertGreater(rep["unique_src"], 200, name)
            self.assertEqual(dst.shape, (256, 3))
            self.assertEqual(dst.dtype, np.uint8)

    def test_system_colours_and_transparency_are_untouched(self):
        for name in palette_names():
            src = load_palette(config.PAL_DIR / name)
            dst = grade_palette(src, "balanced")
            np.testing.assert_array_equal(src[:16], dst[:16])
            np.testing.assert_array_equal(src[249:256], dst[249:256])
            self.assertEqual(tuple(dst[0]), (0, 0, 0))
            self.assertEqual(tuple(dst[168]), (0, 0, 0))

    def test_equal_source_colours_map_to_equal_output(self):
        src = load_palette(config.PAL_DIR / "Palet_7.sap")
        dst = grade_palette(src, "balanced")
        by_src: dict[tuple[int, ...], set[tuple[int, ...]]] = {}
        for i in range(256):
            by_src.setdefault(tuple(int(v) for v in src[i]), set()).add(tuple(int(v) for v in dst[i]))
        self.assertTrue(all(len(v) == 1 for v in by_src.values()))

    def test_collision_repair_on_hard_palette(self):
        # Palet_8 has many adjacent near-duplicate ramp entries that would merge
        # after rounding without repair.
        src = load_palette(config.PAL_DIR / "Palet_8.sap")
        dst = grade_palette(src, "balanced")
        rep = grade_report(src, dst)
        self.assertEqual(rep["unique_src"], 221)
        self.assertEqual(rep["unique_dst"], 221)
        self.assertTrue(rep["injective"])

    def test_variants_and_determinism(self):
        src = load_palette(config.PAL_DIR / "Palet_1.sap")
        a = grade_palette(src, "balanced")
        b = grade_palette(src, "balanced")
        np.testing.assert_array_equal(a, b)
        for variant in VARIANT_PARAMS:
            dst = grade_palette(src, variant)
            self.assertTrue(grade_report(src, dst)["injective"])
            self.assertTrue(np.any(dst != src))
        with self.assertRaises(ValueError):
            grade_palette(src, "nope")

    def test_balanced_grade_is_perceptually_reordering_preserving(self):
        src = load_palette(config.PAL_DIR / "Palet_1.sap")
        dst = grade_palette(src, "balanced")
        lab0 = linear_to_oklab(srgb_to_linear(src.astype(np.float64)))
        lab1 = linear_to_oklab(srgb_to_linear(dst.astype(np.float64)))
        # mid-chroma entries got a little more colourful, neon is pulled down
        c0 = np.hypot(lab0[:, 1], lab0[:, 2])
        c1 = np.hypot(lab1[:, 1], lab1[:, 2])
        self.assertGreater(float(c1[30:120].mean()), float(c0[30:120].mean()))
        self.assertLess(float(c1[16:249].max()), float(c0[16:249].max()))


class PaletteGradeIntegrationTests(unittest.TestCase):
    def test_apply_palette_grade_flushes_decoded_cache(self):
        cat = ClientCatalog()
        try:
            fid = cat.sprite.find(100021, 0, 3).frames[0]
            old = cat.rgba(fid).copy()          # warm the index-keyed RGBA cache
            apply_palette_grade(cat, "balanced")
            new = cat.rgba(fid)
            self.assertTrue(np.array_equal(old[..., 3], new[..., 3]))   # silhouette
            self.assertTrue(np.any(old[..., :3] != new[..., :3]))       # colour changed
            # The transparent index must remain black even after the swap.
            self.assertTrue(np.all(new[old[..., 3] == 0][:, :3] == 0))
        finally:
            cat.close()


if __name__ == "__main__":
    unittest.main()
