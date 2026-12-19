import subprocess
import tempfile
import unittest
from pathlib import Path
class RenderInput(unittest.TestCase):
    def test_batched_vertices_texture_swizzle_and_bindings(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"render"
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-fsanitize=undefined",
                            "-I","runtime/core","tests/native/test_render_input.c","runtime/core/pp_render_batch.c",
                            "runtime/core/pp_input.c","-o",str(exe)],cwd=root,check=True)
            subprocess.run([str(exe)],check=True)

    def test_portable_hud_glyph_spans(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"hud"
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-I","runtime/core",
                            "tests/native/test_hud.c","runtime/core/pp_hud.c","-o",str(exe)],cwd=root,check=True)
            subprocess.run([str(exe)],check=True)
