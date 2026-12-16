import tempfile
import unittest
from pathlib import Path
from pocketport.reconstruction import reconstruct_ds

class ReconstructionTests(unittest.TestCase):
    def test_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "upstream"
            checkout.mkdir()
            tools = checkout / "tools/build_system"
            tools.mkdir(parents=True)
            (tools / "verify_dist.py").write_text("import sys\nfrom pathlib import Path\nassert (Path(sys.argv[1])/'DarkSouls3DS.3dsx').read_bytes()==b'3DSXfixture'\n")
            (checkout / "build.sh").write_text('test "$1" = --runtime-only || exit 2\ntest "$2" = --output || exit 2\nmkdir -p "$3"\nprintf 3DSXfixture > "$3/DarkSouls3DS.3dsx"\n')
            out = root / "private"
            with self.assertRaises(ValueError):
                reconstruct_ds(checkout, out, runtime_only=True)
            report = reconstruct_ds(checkout, out, runtime_only=True, trusted=True)
            self.assertEqual(report["status"], "upstream_verified_build")
            self.assertFalse(report["gameplay_verified"])
            self.assertTrue((out / "report.json").is_file())
            with self.assertRaises(FileExistsError):
                reconstruct_ds(checkout, out, runtime_only=True, trusted=True)
