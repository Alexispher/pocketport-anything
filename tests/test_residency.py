import json
from pathlib import Path
import tempfile
import unittest
from pocketport.residency import analyze_residency


class ResidencyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "memory.json"
        self.data = {"target": "old3ds", "application_bytes": 100,
                     "budget": {"heap": 80, "linear": 60, "vram": 10},
                     "base": {"heap": 10, "linear": 10, "vram": 0},
                     "resources": {"shared": {"heap": 10, "linear": 0, "vram": 0},
                                   "a": {"heap": 40, "linear": 0, "vram": 0},
                                   "b": {"heap": 0, "linear": 40, "vram": 0}},
                     "scenes": {"a": ["shared", "a"], "b": ["shared", "b"]},
                     "transitions": [["a", "b"]]}

    def analyze(self):
        self.path.write_text(json.dumps(self.data), encoding="utf-8")
        return analyze_residency(self.path)

    def test_transition_exceeds_shared_application_budget(self):
        r = self.analyze()
        self.assertTrue(r["scenes"]["a"]["fits_declared_budget"])
        self.assertTrue(r["scenes"]["b"]["fits_declared_budget"])
        self.assertEqual(r["transitions"][0]["headroom_bytes"]["application"], -10)
        self.assertFalse(r["all_fit"])

    def test_unknown_resource_rejected(self):
        self.data["scenes"]["a"].append("missing")
        with self.assertRaises(ValueError):
            self.analyze()

    def test_boolean_bytes_rejected(self):
        self.data["budget"]["heap"] = True
        with self.assertRaises(ValueError):
            self.analyze()
