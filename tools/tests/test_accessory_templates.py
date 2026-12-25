import unittest

from assetforge.server.tables import _bracer_branch, _craft_bracer_stats


class AccessoryTemplateTests(unittest.TestCase):
    def test_branch_from_unique_sign(self):
        self.assertEqual(_bracer_branch(-3, 1, 1), 0)
        self.assertEqual(_bracer_branch(1, -3, 1), 1)
        self.assertEqual(_bracer_branch(1, 1, -3), 2)
        self.assertEqual(_bracer_branch(60, 0, 0), 0)
        self.assertEqual(_bracer_branch(0, 0, 60), 2)

    def test_midpoint_and_stronger_group(self):
        # 1 档两条强度取较高一组 -> -2/+2/+2
        self.assertEqual(_craft_bracer_stats("合成手环 1", -3, 1, 1), (-2, 2, 2))
        self.assertEqual(_craft_bracer_stats("合成手环 1", -2, 0, 0), (-2, 2, 2))
        self.assertEqual(_craft_bracer_stats("合成手环 1", 1, 1, -3), (2, 2, -2))
        # 4 档描述中值
        self.assertEqual(_craft_bracer_stats("合成手环 4", 6, -4, -4), (8, -2, -2))
        # 10 档原范围 60~90，中值 +75
        self.assertEqual(_craft_bracer_stats("合成手环 10", 60, 0, 0), (75, 0, 0))

    def test_other_accessories_untouched(self):
        self.assertIsNone(_craft_bracer_stats("合成首饰 1", 0, 0, 0))
        self.assertIsNone(_craft_bracer_stats("合成戒指 1", 0, 0, 0))
        self.assertIsNone(_craft_bracer_stats("合成手环 11", 60, 0, 0))


if __name__ == "__main__":
    unittest.main()
