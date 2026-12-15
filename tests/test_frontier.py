import ctypes
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pocketport.frontier import platform_matrix, route, probe, rpf_header, rage_inventory, obj_to_ppmg
from pocketport.ppc_block import interpret, emit_c
from pocketport.skyrim.nif import decode_mesh

class FrontierTests(unittest.TestCase):
    def test_platforms_and_reverse_route(self):
        ids={x["id"] for x in platform_matrix()["platforms"]}
        self.assertTrue({"ps1","ps2","ps3","ps4","ps5","xbox","xbox360","xboxone","switch","switch2","pc","wii","wiiu","psp","gb","gbc","gba","new3ds"}<=ids)
        self.assertEqual(route("new3ds","pc",has_source=True)["routes_to_investigate"][0],"source-adaptation")
        self.assertEqual(route("xbox360","new3ds")["native_compatibility"],"unverified")
        with self.assertRaises(ValueError): route("bad","pc")
    def test_headers(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.bin"
            for magic,n,fmt in [(b"XBEH",0x178,"XBE"),(b"XEX2",24,"XEX2"),(b"NSO0",0x100,"NSO"),(b"~PSP",40,"PSP wrapper")]:
                p.write_bytes(magic+b"\0"*(n-4))
                self.assertEqual(probe(p)["format"],fmt)
            p.write_bytes(b"XEX2")
            with self.assertRaises(ValueError): probe(p)
            p.write_bytes(struct.pack("<4sHH6I",b"3DSX",32,8,0,0,4,0,0,0)+b"\0"*28)
            self.assertEqual(probe(p)["code_bytes"],4)
            p.write_bytes(b"\0"*256+b"NCCH"+b"\0"*252)
            self.assertIn("new3ds",probe(p)["platform_candidates"])
    def test_rpf_bounds_and_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.rpf"
            for endian,magic in [("<",b"7FPR"),(">",b"RPF7")]:
                p.write_bytes(magic+struct.pack(endian+"3I",1,4,0)+b"\0"*20)
                self.assertEqual(rpf_header(p)["toc_end"],36)
            (Path(d)/"thing.ydr").write_bytes(b"abc")
            self.assertEqual(rage_inventory(d)["groups"]["model"]["disk_bytes"],3)
            p.write_bytes(b"7FPR"+struct.pack("<3I",1000,0,0))
            with self.assertRaises(ValueError): rpf_header(p)
            with self.assertRaises(ValueError): rage_inventory(d,max_files=1)
    def test_obj_bridge(self):
        with tempfile.TemporaryDirectory() as d:
            p,o=Path(d)/"a.obj",Path(d)/"a.ppmg"
            p.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 0 1\nvn 0 0 1\nf 1/1/1 2/2/1 3/3/1\n")
            self.assertEqual(obj_to_ppmg(p,o)["triangles"],1)
            m=decode_mesh(o.read_bytes())
            self.assertEqual(m.vertices[1],(1,0,0,0,0,1,1,0))
            self.assertEqual(m.triangles,((0,1,2),))
            with self.assertRaises(FileExistsError): obj_to_ppmg(p,o)
    def test_gb(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.gb"
            data=bytearray(32768)
            data[0x14d]=(-25)&255
            p.write_bytes(data)
            self.assertIn("gb",probe(p)["platform_candidates"])
            data[0x14d]^=1
            p.write_bytes(data)
            with self.assertRaises(ValueError): probe(p)
    def test_ppc_interpreter_and_c(self):
        words=[(14<<26)|(3<<21)|0xffff, (14<<26)|(4<<21)|(3<<16)|2,
               (24<<26)|(4<<21)|(5<<16)|0x8000,
               (31<<26)|(6<<21)|(4<<16)|(5<<11)|(266<<1),
               (31<<26)|(7<<21)|(6<<16)|(4<<11)|(40<<1)]
        data=struct.pack(">5I",*words)
        initial=[0]*32
        initial[0]=99
        expected=interpret(data,initial)
        self.assertEqual(expected[3:8],[0xffffffff,1,0x8001,0x8002,0xffff7fff])
        with self.assertRaises(ValueError): emit_c(struct.pack(">I",0x48000000))
        with self.assertRaises(ValueError): emit_c(struct.pack(">I",(31<<26)|(266<<1)|1))
        cc=shutil.which("cc")
        if not cc: self.skipTest("C compiler unavailable")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.c"
            p.write_text(emit_c(data)+"\nint main(void) { uint32_t r[32]={99}; pp_ppc_block(r); return !(r[3]==UINT32_C(4294967295) && r[4]==1 && r[5]==32769 && r[6]==32770 && r[7]==UINT32_C(4294934527)); }\n")
            exe=Path(d)/"test"
            subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)
    def test_cli(self):
        p=subprocess.run([sys.executable,"-m","pocketport","frontier-route","new3ds","pc","--has-source"],check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(p.stdout)["target"],"pc")
