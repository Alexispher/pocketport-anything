import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from pocketport.asset_lz4 import encode_asset
from pocketport.resource_pack import build_pack

class ArenaStream(unittest.TestCase):
    def test_stress_generation_handles_and_lz4_pack_cache(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"raw").write_bytes(b"A"*64)
            encode_asset(p/"raw",p/"encoded")
            (p/"second").write_bytes(b"test")
            (p/"bad").write_bytes(b"PPL4\x40\x00\x00\x00\x00")
            (p/"manifest.json").write_text(json.dumps({"resources":[{"id":i+1,"path":v}
                for i,v in enumerate(("encoded","second","bad"))]}))
            build_pack(p/"manifest.json",p/"pack")
            exe=p/"test"
            sources=["pp_arena","pp_asset_stream","pp_pack","pp_cache","pp_lz4"]
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-fsanitize=undefined",
                            "-I","runtime/core","tests/native/test_arena_stream.c",
                            *["runtime/core/"+v+".c" for v in sources],"-o",str(exe)],cwd=root,check=True)
            subprocess.run([str(exe),str(p/"pack")],check=True)

    def test_memory_ring_wrap_and_export(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"memory"
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-I","runtime/core",
                            "tests/native/test_memory_ring.c","runtime/core/pp_telemetry.c","-o",str(exe)],
                           cwd=root,check=True)
            subprocess.run([str(exe)],check=True)
