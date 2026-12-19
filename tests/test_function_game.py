from pathlib import Path
import subprocess
import unittest

class GameplayIntegrationTests(unittest.TestCase):
    def test_both_guest_scoring_functions(self):
        subprocess.run(["python3","-m","scripts.function_smoke"], cwd=Path(__file__).resolve().parents[1],check=True,timeout=60)
