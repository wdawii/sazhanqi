import unittest

from assetforge.webapp import BrowserApp


class BattleThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()

    def test_representative_ground_biomes(self):
        expected = {
            1000: "grass",   # Samgir green ground
            2000: "sand",    # Marina warm pale sand
            3000: "grass",   # Jaja
            4000: "water",   # Karutana blue shore
            31701: "cave",   # dark grey cavern
            60340: "lava",   # red volcanic ground
        }
        for mid, theme in expected.items():
            m = self.app.play_map(mid)
            sp = m["spawn"]
            self.assertEqual(self.app.play_battle_theme(mid, sp["e"], sp["s"]), theme, mid)
            self.assertEqual(m["battle_theme"], theme, mid)

    def test_all_themes_are_known_and_invalid_falls_back(self):
        known = {"grass", "sand", "snow", "cave", "lava", "water"}
        for mid in self.app.valid_maps:
            d = self.app.map_data(mid)
            if d is None:
                continue
            got = self.app.play_battle_theme(mid, d.width // 2, d.height // 2)
            self.assertIn(got, known, mid)
        self.assertEqual(self.app.play_battle_theme(999999, 0, 0), "grass")


if __name__ == "__main__":
    unittest.main()
