import os
import shutil
import unittest
from pathlib import Path

from assetforge.unit_styles import ENV_DIR, styled_unit_count, styled_unit_exists, styled_unit_png, unit_style_dir


class UnitStyleOverlayTests(unittest.TestCase):
    def setUp(self):
        self.old = os.environ.get(ENV_DIR)
        self.root = Path(__file__).resolve().parents[2] / ".tools" / f"test-unit-styles-{os.getpid()}"
        shutil.rmtree(self.root, ignore_errors=True)
        self.root.mkdir(parents=True)
        os.environ[ENV_DIR] = str(self.root)
        (self.root / "123.png").write_bytes(b"styled-png-bytes")

    def tearDown(self):
        if self.old is None:
            os.environ.pop(ENV_DIR, None)
        else:
            os.environ[ENV_DIR] = self.old
        shutil.rmtree(self.root, ignore_errors=True)

    def test_overlay_by_frame_id_and_absent_frames_fall_back(self):
        self.assertEqual(unit_style_dir(), self.root)
        self.assertEqual(styled_unit_png(123), b"styled-png-bytes")
        self.assertIsNone(styled_unit_png(124))
        self.assertEqual(styled_unit_count(), 1)
        self.assertTrue(styled_unit_exists(123))
        self.assertFalse(styled_unit_exists(124))

    def test_non_numeric_lookup_is_not_a_path_traversal(self):
        self.assertIsNone(styled_unit_png("../123"))


if __name__ == "__main__":
    unittest.main()
