import unittest

from assetforge.webapp import BrowserApp


class BridgePassabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()

    def test_forced_walk_bridge_over_water_is_passable(self):
        # Original map100/200 bridges are hit=2 forced-walk props over hit=0
        # water. Point-checking each layer separately incorrectly blocked them.
        for mid, e, s in ((100, 585, 363), (200, 374, 308), (200, 596, 442)):
            d = self.app.map_data(mid)
            i = s * d.width + e
            prop = self.app.cat.adrn[self.app.cat.adrn.by_map_id[d.objects[i]]]
            self.assertEqual(prop.hit, 2)
            self.assertTrue(self.app._play_walkable(d, e, s), (mid, e, s))

    def test_normal_blocked_water_stays_blocked(self):
        d = self.app.map_data(100)
        self.assertFalse(self.app._play_walkable(d, 0, 0))

    def test_map_payload_exposes_complete_block_grid(self):
        m = self.app.play_map(100)
        d = self.app.map_data(100)
        self.assertEqual(len(m["block"]), d.width * d.height)
        self.assertEqual(m["block"][363 * d.width + 585], 0)  # bridge forced-walk
        self.assertEqual(m["block"][0], 1)                     # ordinary water
        self.assertEqual(set(m["block"]), {0, 1})

    def test_bridge_footprint_cells_are_passable(self):
        # prop14008 has occ 2x2. The original algorithm spreads hit=2 from its
        # anchor toward -rows/+cols; all covered cells must be walkable.
        d = self.app.map_data(100)
        for e, s in ((585, 363), (586, 363), (585, 362), (586, 362)):
            self.assertTrue(self.app._play_walkable(d, e, s), (e, s))


if __name__ == "__main__":
    unittest.main()
