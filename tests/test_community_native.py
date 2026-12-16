import unittest
from pathlib import Path
import tempfile
from unittest.mock import patch
from pocketport.community_native import stereo_shift, rt64_build

class CommunityNativeTests(unittest.TestCase):
    def test_screen_plane(self):
        self.assertEqual(stereo_shift(10, 10, .05)["left_px"], 0)
        self.assertEqual(stereo_shift(1, 10, .05, slider=0)["left_px"], 0)
    def test_limit_and_symmetry(self):
        r = stereo_shift(1, 10, .05)
        self.assertEqual(r["left_px"], 12)
        self.assertEqual(r["right_px"], -12)
        self.assertTrue(r["clamped"])
    def test_invalid_depth(self):
        with self.assertRaises(ValueError):
            stereo_shift(0, 10, .05)
    def test_build_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for n in ("cmake", "toolchain.cmake", "CMakeLists.txt"):
                (root/n).write_text("fixture")
            def run(args, dest, timeout):
                if "--build" in args:
                    build = Path(args[2])
                    build.mkdir()
                    (build/"app.3dsx").write_bytes(b"3DSXfixture")
                return 0
            with patch("pocketport.community_native.run_logged", side_effect=run):
                r = rt64_build(root/"cmake", root, root/"toolchain.cmake", root/"out", trusted=True)
            self.assertEqual(r["returncode"], 0)
            self.assertIn("app.3dsx", r["artifacts"])
            self.assertFalse(r["gameplay_verified"])
