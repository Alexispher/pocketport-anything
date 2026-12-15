import importlib.util
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from pocketport.isa_blocks import decode, interpret, emit_c

ROOT=Path(__file__).resolve().parent.parent
EX=ROOT/"examples"/"frontier-benchmark"
spec=importlib.util.spec_from_file_location("frontier_fixture",EX/"generate.py")
fixture=importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)

class ISABlockTests(unittest.TestCase):
    def test_register_semantics(self):
        inputs=fixture.fixtures()
        self.assertEqual(interpret(inputs["arm32"],"arm32",[0]*32)[:4],[40,42,32,42])
        self.assertEqual(interpret(inputs["arm64"],"arm64",[0]*32)[:4],[40,42,5,65536])
        self.assertEqual(interpret(inputs["x86"],"x86",[0]*32)[:2],[40,4294967255])
        self.assertEqual(interpret(inputs["x86-64"],"x86-64",[0]*32)[:2],[40,2**64-41])
        hi=struct.pack("<2I",0xd2800020,0xf2e24680) # MOVZ x0, #1; MOVK x0, #0x1234, LSL #48
        self.assertEqual(interpret(hi,"arm64",[0]*32)[0],0x1234000000000001)
        r=[0]*32; r[1]=2**64-1
        self.assertEqual(interpret(bytes.fromhex("89c8"),"x86-64",r)[0],2**32-1)
    def test_rejections(self):
        for isa,data in [("arm32",struct.pack("<I",0xea000000)),
                         ("arm32",struct.pack("<I",0xe2900001)),
                         ("arm64",struct.pack("<I",0xb1000400)),
                         ("arm64",struct.pack("<I",0x910007e0)),
                         ("x86",bytes.fromhex("8b00")),("x86-64",bytes.fromhex("48b801"))]:
            with self.subTest(isa=isa,data=data):
                with self.assertRaises(ValueError): decode(data,isa)
    def test_host_benchmark(self):
        cc=shutil.which("cc")
        if not cc: self.skipTest("No host C compiler")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            fixture.generate(p/"generated.c")
            subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror",str(p/"generated.c"),str(EX/"main.c"),"-o",str(p/"bench")],check=True)
            out=subprocess.check_output([str(p/"bench")],text=True)
            self.assertEqual(out.count("PASS"),9)
