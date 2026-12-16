import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from pocketport.community_qa import azahar_test, luma_snapshot

class CommunityQATests(unittest.TestCase):
    def test_azahar_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("tool", "app.3dsx", "smoke.json"):
                (root / name).write_text("fixture")
            calls = []
            def execute(args, dest, timeout, env=None):
                calls.append(args)
                Path(dest).write_text("fixture")
                return 0
            with patch("pocketport.community_qa.run_logged", side_effect=execute):
                report = azahar_test(root/"tool", root/"app.3dsx", root/"smoke.json", root/"out", trusted=True)
            self.assertEqual(report["status"], "sequence_exit_zero")
            self.assertEqual([x[3] for x in calls], ["launch", "sequence", "stop"])
            self.assertFalse(report["hardware_verified"])
    def test_luma_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bridge = root/"bridge"
            bridge.write_text("fixture")
            def execute(args, dest, timeout, env=None):
                Path(dest).write_text("fixture")
                if args[2] == "shot":
                    Path(args[-1]).write_bytes(b"\x89PNG\r\n\x1a\n")
                return 0
            with patch("pocketport.community_qa.run_logged", side_effect=execute):
                report = luma_snapshot(bridge, root/"out", trusted=True)
            self.assertEqual(report["status"], "snapshot_captured")
            self.assertFalse(report["gameplay_verified"])
    def test_explicit_trust(self):
        with self.assertRaises(ValueError):
            azahar_test("tool", "app", "seq", "out")
        with self.assertRaises(ValueError):
            luma_snapshot("bridge", "out")
