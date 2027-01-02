import unittest

from assetforge.webapp import BrowserApp


class MammothBusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()

    def test_six_original_mammoth_routes_and_fares(self):
        routes = self.app._play_buses()
        self.assertEqual({r["id"] for r in routes}, {"bus", "bus2", "bus3", "bus4", "bus5", "bus6"})
        expected = {
            "bus": (100, 50, 66, "萨姆吉尔～玛丽那丝", 7, 7),
            "bus2": (200, 50, 45, "加加～卡鲁它那", 1, 7),
            "bus3": (100, 25, 10, "萨姆吉尔～柯奥", 7, 7),
            "bus4": (100, 30, 15, "玛丽那丝～柯奥", 7, 7),
            "bus5": (200, 20, 55, "加加～塔姆塔姆", 1, 7),
            "bus6": (200, 40, 109, "卡鲁它那～塔姆塔姆", 7, 7),
        }
        for r in routes:
            mid, fare, n, name, forward_dir, reverse_dir = expected[r["id"]]
            self.assertEqual((r["map"], r["fare"], len(r["points"]), r["name"]), (mid, fare, n, name))
            self.assertEqual(r["wait"], 180)
            # v8.74: follow the adjacent four-block stone rail. N-S rails
            # at map100/Karutana/Tamtam use down-right7; Jaja's E-W rails use
            # its original buses' down-left heading1.
            self.assertEqual(r["dir"], forward_dir)
            self.assertEqual(r["reverseDir"], reverse_dir)
            # Arrival cells must not be the parked bus/terminal cell, so the
            # rider and the synthetic return mammoth never overlap.
            self.assertNotEqual((r["arrivalForward"]["e"], r["arrivalForward"]["s"]), (r["points"][-1]["e"], r["points"][-1]["s"]))
            self.assertNotEqual((r["arrivalReverse"]["e"], r["arrivalReverse"]["s"]), (r["points"][0]["e"], r["points"][0]["s"]))
            self.assertNotEqual((r["arrivalForward"]["e"], r["arrivalForward"]["s"]), (r["arrivalReverse"]["e"], r["arrivalReverse"]["s"]))
            self.assertTrue(r["msgGettingOn"])
            self.assertTrue(r["msgStone"])
            self.assertTrue(r["msgStart"])
            self.assertTrue(r["msgEnd"])
            self.assertEqual(len(r["deniedItems"]), 12)
        by_id = {r["id"]: r for r in routes}
        self.assertEqual(by_id["bus"]["reverseDir"], by_id["bus4"]["dir"])
        self.assertEqual(by_id["bus2"]["reverseDir"], by_id["bus6"]["dir"])
        self.assertEqual(by_id["bus3"]["reverseDir"], by_id["bus4"]["reverseDir"])
        self.assertEqual(by_id["bus5"]["reverseDir"], by_id["bus6"]["reverseDir"])
        self.assertEqual(by_id["bus"]["dir"], by_id["bus3"]["dir"])
        self.assertEqual(by_id["bus2"]["dir"], by_id["bus5"]["dir"])
        self.assertEqual({by_id["bus"]["dir"], by_id["bus3"]["dir"], by_id["bus4"]["dir"]}, {7})
        self.assertEqual({by_id["bus2"]["dir"], by_id["bus5"]["dir"]}, {1})
        self.assertEqual(by_id["bus6"]["dir"], 7)
        self.assertEqual({r["reverseDir"] for r in routes}, {7})
        self.assertEqual(by_id["bus"]["originalDir"], 4)
        self.assertEqual(by_id["bus6"]["originalDir"], 4)
        self.assertEqual(by_id["bus"]["dir"], (by_id["bus"]["originalDir"] + 3) % 8)
        self.assertEqual(by_id["bus2"]["dir"], (by_id["bus2"]["originalDir"] + 3) % 8)
        self.assertEqual(by_id["bus"]["dir"], 7)   # real original diagonal frame, no canvas rotation
        self.assertEqual(by_id["bus6"]["dir"], (by_id["bus6"]["originalDir"] + 3) % 8)

    def test_original_bus_npcs_now_resolve_as_bus_kind(self):
        for r in self.app._play_buses():
            d = self.app.play_npc(r["map"], r["npcE"], r["npcS"])
            self.assertIsNotNone(d)
            self.assertEqual(d["kind"], "bus")
            self.assertEqual(d["name"], "长毛象公交")
            self.assertEqual(d["graphic"], 100355)
            self.assertEqual(d["bus"]["id"], r["id"])
            self.assertIn(r["name"], d["text"])
            self.assertIn(str(r["fare"]) + " G", d["text"])
            self.assertFalse(d["warp"])
            self.assertFalse(d["shop"])

    def test_map_payload_exposes_all_routes_for_client_ride(self):
        self.assertEqual([r["id"] for r in self.app.play_map(100)["buses"]], ["bus", "bus3", "bus4"])
        self.assertEqual({r["id"] for r in self.app.play_map(200)["buses"]}, {"bus2", "bus5", "bus6"})
        all_routes = self.app._play_buses()
        self.assertEqual(len({(r["map"], r["points"][-1]["e"], r["points"][-1]["s"]) for r in all_routes}), 6)
        # Every route has at least one original NPC facing attachment match.
        for mid in (100, 200):
            m = self.app.play_map(mid)
            for r in m["buses"]:
                npc = next(n for n in m["npcs"] if n["e"] == r["npcE"] and n["s"] == r["npcS"])
                self.assertEqual(npc["kind"], "bus")
                self.assertEqual(npc["name"], "长毛象公交")

    def test_all_eight_original_directions_and_hd_graphic_metadata(self):
        for direction in range(8):
            walked = self.app.play_anim(100355, direction, 4)
            self.assertEqual(len(walked["frames"]), 6, direction)
        down_right = self.app.play_graphic(100355, 7)
        self.assertEqual(down_right["image"], 119172)
        self.assertEqual((down_right["w"], down_right["h"], down_right["ox"], down_right["oy"]), (96, 112, -41, -81))
        self.assertEqual(down_right.get("unitStyle"), "soft-focus")

    def test_dense_walk_routes_are_real_adjacent_walkable_cells(self):
        steps = {"bus": 699, "bus2": 470, "bus3": 279, "bus4": 355, "bus5": 341, "bus6": 658}
        for r in self.app._play_buses():
            w = r["walkForward"]
            block = self.app._play_block_grid(self.app.map_data(r["map"]))
            d = self.app.map_data(r["map"])
            self.assertEqual(len(w) - 1, steps[r["id"]], r["id"])
            self.assertEqual((w[0]["e"], w[0]["s"]), (r["npcE"], r["npcS"]))
            self.assertEqual((w[-1]["e"], w[-1]["s"]), (r["points"][-1]["e"], r["points"][-1]["s"]))
            self.assertEqual(r["walkReverse"], list(reversed(w)))
            for a, b in zip(w, w[1:]):
                self.assertLessEqual(max(abs(b["e"] - a["e"]), abs(b["s"] - a["s"])), 1)
                self.assertEqual(block[b["s"] * d.width + b["e"]], 0)
            # Never cut a blocked diagonal corner.
            for a, b in zip(w, w[1:]):
                if a["e"] != b["e"] and a["s"] != b["s"]:
                    self.assertEqual(block[a["s"] * d.width + b["e"]], 0)
                    self.assertEqual(block[b["s"] * d.width + a["e"]], 0)


if __name__ == "__main__":
    unittest.main()
