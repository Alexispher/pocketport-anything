import tempfile
import unittest
from pathlib import Path
from pocketport.community import catalog, inspect_local, preflight

class CommunityTests(unittest.TestCase):
    def test_routes(self):
        tools = catalog("ps1")["tools"]
        self.assertIn("psx2ctr", tools)
        self.assertNotIn("rt64-3ds", tools)
        self.assertIn("mcp-azahar", tools)
        self.assertEqual(len(catalog()["tools"]), 13)
    def test_bad_route(self):
        with self.assertRaises(ValueError):
            catalog("unknown")
    def test_inspect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "LICENSE").write_bytes(b"example")
            report = inspect_local("psx2ctr", root)
            self.assertEqual(len(report["files"]["LICENSE"]), 64)
            self.assertFalse(report["execution_verified"])
            self.assertTrue(report["license_review_required"])
    def test_missing(self):
        with self.assertRaises(ValueError):
            inspect_local("unknown", ".")
    def test_probe(self):
        self.assertFalse(preflight()["execution_verified"])

if __name__ == "__main__":
    unittest.main()
