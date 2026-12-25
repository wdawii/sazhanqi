import unittest

from assetforge.server.tables import _craft_armor_stats, _normalize_craft_armor_name


class ArmorTemplateTests(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(_craft_armor_stats("合成兜 1"), (0, 2, -1))
        self.assertEqual(_craft_armor_stats("合成兜 20"), (0, 36, -9))
        self.assertEqual(_craft_armor_stats("合成帽 1"), (0, 1, 0))
        self.assertEqual(_craft_armor_stats("合成帽 20"), (0, 18, 0))
        self.assertEqual(_craft_armor_stats("合成铠 1"), (0, 3, -2))
        self.assertEqual(_craft_armor_stats("合成铠 20"), (0, 72, -22))
        self.assertEqual(_craft_armor_stats("合成服 1"), (0, 2, 0))
        self.assertEqual(_craft_armor_stats("合成服 20"), (0, 45, 0))

    def test_legacy_name(self):
        self.assertEqual(_normalize_craft_armor_name("合成防具 4 [火]"), "合成帽 4 [火]")
        self.assertEqual(_craft_armor_stats("合成帽 20 [火]"), (0, 18, 0))

    def test_non_template(self):
        self.assertIsNone(_craft_armor_stats("合成帽 21"))
        self.assertIsNone(_craft_armor_stats("测试用合成帽 20"))


if __name__ == "__main__":
    unittest.main()
