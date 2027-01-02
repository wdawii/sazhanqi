import unittest

from assetforge import unit_styles
from assetforge.webapp import BrowserApp


class PlayerAppearanceCatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()

    def test_all_twelve_types_four_colours_exist(self):
        bases = [100000 + who * 20 + color * 5 for who in range(12) for color in range(4)]
        self.assertEqual(len(bases), 48)
        for base in bases:
            self.assertIn(base, self.app.cat.sprite.anims)
        # Female half: Douding-mei .. La-mei, four colours each.
        for who in range(6, 12):
            for color in range(4):
                base = 100000 + who * 20 + color * 5
                self.assertTrue(100120 <= base <= 100235)
                for direction in range(8):
                    for action in range(6):
                        meta = self.app.play_anim(base, direction, action)
                        self.assertTrue(meta and meta["frames"], (base, direction, action))
                        self.assertTrue(all(f.get("unitStyle") == "soft-focus" for f in meta["frames"]), (base, direction, action))

    def test_all_48_portraits_exist_and_are_styled(self):
        for who in range(12):
            for color in range(4):
                index = who * 4 + color
                preview = 10201 + index * 1528
                self.assertTrue(unit_styles.styled_unit_exists(preview), preview)
                payload = self.app.play_image_png(preview, styled=True)
                self.assertTrue(payload and payload[:8] == b"\x89PNG\r\n\x1a\n", preview)

    def test_portable_exporter_packages_all_48_portraits(self):
        from export_static import PLAYER_PREVIEW_ANIMS
        self.assertEqual(len(PLAYER_PREVIEW_ANIMS), 48)
        self.assertEqual(PLAYER_PREVIEW_ANIMS[0], 10201)
        self.assertEqual(PLAYER_PREVIEW_ANIMS[-1], 82017)


if __name__ == "__main__":
    unittest.main()
