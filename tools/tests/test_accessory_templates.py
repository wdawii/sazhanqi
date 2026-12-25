import unittest

from assetforge.server.tables import _bracer_branch, _craft_bracer_stats


class AccessoryTemplateTests(unittest.TestCase):
    def test_branch_from_unique_sign(self):
        self.assertEqual(_bracer_branch(-3, 1, 1), 0)
        self.assertEqual(_bracer_branch(1, -3, 1), 1)
        self.assertEqual(_bracer_branch(1, 1, -3), 2)
        self.assertEqual(_bracer_branch(60, 0, 0), 0)
        self.assertEqual(_bracer_branch(0, 0, 60), 2)

    def test_positive_single_stat_branches(self):
        # 1 档攻击分支只加攻击；防御/敏捷分支同理
        self.assertEqual(_craft_bracer_stats("合成手环 1", -3, 1, 1), (1, 0, 0))
        self.assertEqual(_craft_bracer_stats("合成手环 1", 1, -3, 1), (0, 1, 0))
        self.assertEqual(_craft_bracer_stats("合成手环 1", 1, 1, -3), (0, 0, 1))
        self.assertEqual(_craft_bracer_stats("合成手环 4", 6, -4, -4), (11, 0, 0))
        # 10 档原范围 60~90，中值 +75
        self.assertEqual(_craft_bracer_stats("合成手环 10", 60, 0, 0), (30, 0, 0))

    def test_other_accessories_untouched(self):
        self.assertIsNone(_craft_bracer_stats("合成首饰 1", 0, 0, 0))
        self.assertIsNone(_craft_bracer_stats("合成戒指 1", 0, 0, 0))
        self.assertIsNone(_craft_bracer_stats("合成手环 11", 60, 0, 0))


if __name__ == "__main__":
    unittest.main()
