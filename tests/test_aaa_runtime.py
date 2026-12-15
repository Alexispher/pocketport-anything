import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class AAARuntimeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "host C compiler unavailable")
    def test_fixed_tick_and_pinned_cache(self):
        root = Path(__file__).resolve().parents[1]
        core = root / "runtime" / "core"
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / ("aaa-runtime.exe" if os.name == "nt" else "aaa-runtime")
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-I", str(core),
                            str(core / "pp_frame.c"), str(core / "pp_cache.c"),
                            str(root / "tests" / "native" / "test_aaa_runtime.c"), "-o", str(exe)],
                           check=True, timeout=30)
            run = subprocess.run([str(exe)], check=True, capture_output=True, text=True, timeout=10)
            self.assertEqual(run.stdout.splitlines(), ["frame: PASS", "cache: PASS"])
