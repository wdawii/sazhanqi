import json
import sqlite3
import unittest
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "clean-game"
WEB = CLEAN / "web"
UNIT_IMAGE = WEB / "api" / "play" / "unit-image"


class Unit2xRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = sqlite3.connect(CLEAN / "content.db")
        cls.rows = cls.con.execute(
            "SELECT anim_id,direction,action,payload_json FROM runtime_animations"
        ).fetchall()
        cls.graphics = cls.con.execute(
            "SELECT payload_json FROM runtime_graphics").fetchall()
        cls.assets = {row[0] for row in cls.con.execute(
            "SELECT path FROM runtime_assets")}

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def _sample_frame(self, anim, direction, action):
        row = self.con.execute(
            "SELECT payload_json FROM runtime_animations "
            "WHERE anim_id=? AND direction=? AND action=?",
            (anim, direction, action)).fetchone()
        self.assertIsNotNone(row, (anim, direction, action))
        payload = json.loads(row[0])
        frame = payload["frames"][0]
        return frame

    def test_all_unit_frames_and_graphics_use_the_2x_soft_focus_cache(self):
        frame_count = 0
        image_ids = set()
        for _anim, _direction, _action, text in self.rows:
            for frame in json.loads(text).get("frames", []):
                frame_count += 1
                image_ids.add(int(frame["image"]))
                self.assertEqual(frame.get("unitStyle"), "soft-focus")
        for (text,) in self.graphics:
            payload = json.loads(text)
            image_ids.add(int(payload["image"]))
            self.assertEqual(payload.get("unitStyle"), "soft-focus")
        prop_ids = {
            4785, 4786, 5003, 4916, 4847, 4849, 4929, 4932, 4931, 4926,
            5599, 5600, 5601, 5730, 5727, 5738, 5456, 5728, 4927, 4933, 4930,
        }
        expected_ids = image_ids | prop_ids
        installed_ids = {int(path.stem) for path in UNIT_IMAGE.glob("*.png")}
        self.assertEqual(frame_count, 171009)
        self.assertEqual(len(image_ids), 85968 + 118)
        self.assertEqual(len(expected_ids), 86107)
        self.assertEqual(installed_ids, expected_ids)
        self.assertEqual(len([p for p in self.assets
                              if p.startswith("api/play/unit-image/")]), 86107)
        self.assertFalse(any(p.startswith("api/play/image/") for p in self.assets))
        self.assertFalse(any(p.startswith("api/play/hd/") for p in self.assets))
        self.assertFalse((WEB / "api" / "play" / "image").exists())
        self.assertFalse((WEB / "api" / "play" / "hd").exists())
        self.assertFalse((WEB / "manifest.json").exists())

    def test_runtime_unit_images_are_exactly_2x_logical_dimensions(self):
        samples = [
            self._sample_frame(100021, 3, 3),
            self._sample_frame(100388, 7, 3),
            self._sample_frame(100373, 3, 3),
            self._sample_frame(100355, 6, 0),
        ] + [json.loads(text) for (text,) in self.graphics[:1]]
        for frame in samples:
            path = UNIT_IMAGE / f"{int(frame['image'])}.png"
            self.assertTrue(path.is_file(), path)
            with Image.open(path) as im:
                self.assertEqual(im.mode, "RGBA")
                self.assertEqual(im.size, (int(frame["w"]) * 2, int(frame["h"]) * 2))
        # One of the battle unit-prop frames referenced directly by BATTLE_PROP_ART.
        with Image.open(UNIT_IMAGE / "4785.png") as im:
            self.assertEqual(im.size, (168, 134))

    def test_unused_reference_media_is_absent_from_clean_game(self):
        self.assertEqual(len(list((WEB / "api" / "play" / "uiart").glob("*.png"))), 16)
        for name in ("face-100020-0", "panel-26042", "widget-left"):
            self.assertFalse((WEB / "api" / "play" / "uiart" / (name + ".png")).exists())


if __name__ == "__main__":
    unittest.main()
