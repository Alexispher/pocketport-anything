import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

SPEC = importlib.util.spec_from_file_location("recomp_bundle", Path(__file__).resolve().parents[1] / "scripts/recomp_bundle.py")
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)

class PSX2CTRAdapterTests(unittest.TestCase):
    def test_cli_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tool = root / "lift.py"
            tool.write_text("import argparse\nfrom pathlib import Path\np=argparse.ArgumentParser()\np.add_argument('--config',required=True)\np.add_argument('--exe',required=True)\np.add_argument('--out',required=True)\na=p.parse_args()\nassert Path(a.exe).read_bytes()==b'fixture'\n(Path(a.out)/'fixture.c').write_text('int fixture(void){return 42;}')\n")
            config = root / "config.json"
            config.write_text("{}")
            exe = root / "fixture.exe"
            exe.write_bytes(b"fixture")
            out = root / "output.zip"
            report = adapter.run("psx2ctr", out, trusted=True, tool=tool, config=config, elf=exe)
            self.assertEqual(report["provider"], "psx2ctr")
            with zipfile.ZipFile(out) as z:
                self.assertIn("fixture.c", z.namelist())
            with self.assertRaises(FileExistsError):
                adapter.run("psx2ctr", out, trusted=True, tool=tool, config=config, elf=exe)

    def test_explicit_trust(self):
        with self.assertRaises(ValueError):
            adapter.run("psx2ctr", "unused.zip")
