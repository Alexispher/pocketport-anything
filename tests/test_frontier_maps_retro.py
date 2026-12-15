import struct
import tempfile
from pathlib import Path
import shutil
import subprocess
import unittest
from pocketport.image_map import image_map, extract_code
from pocketport.retro_blocks import emit_c

class ImageTests(unittest.TestCase):
    def test_elf32(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.elf"; q=Path(d)/"out.bin"
            ident=b"\x7fELF"+bytes([1,1,1])+bytes(9)
            h=struct.pack("<HHIIIIIHHHHHH",2,40,1,0x1000,52,0,0,52,32,1,0,0,0)
            ph=struct.pack("<8I",1,84,0x1000,0x1000,4,8,5,1)
            p.write_bytes(ident+h+ph+b"ABCD")
            m=image_map(p)
            self.assertEqual(m["architecture"],"arm32")
            self.assertEqual(m["segments"][0]["memory_bytes"],8)
            extract_code(p,q,"load-0",1,3)
            self.assertEqual(q.read_bytes(),b"BCD")
            with self.assertRaises(ValueError): extract_code(p,q,"load-0",3,2)
            with self.assertRaises(FileExistsError): extract_code(p,q,"load-0",0,1)
            p.write_bytes(ident+h+ph+b"ABC")
            with self.assertRaises(ValueError): image_map(p)
    def test_elf64_big_endian(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.elf"
            ident=b"\x7fELF"+bytes([2,2,1])+bytes(9)
            h=struct.pack(">HHIQQQIHHHHHH",2,21,1,0x100000000,64,0,0,64,56,1,0,0,0)
            ph=struct.pack(">II6Q",1,5,120,0x100000000,0,4,4,1)
            p.write_bytes(ident+h+ph+b"1234")
            self.assertEqual(image_map(p)["architecture"],"ppc64")
    def test_3dsx_and_dol(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.3dsx"; q=Path(d)/"out"
            p.write_bytes(struct.pack("<4sHH6I",b"3DSX",32,8,0,0,4,4,8,4)+bytes(24)+b"CODE"+b"READ"+b"DATA")
            self.assertEqual(image_map(p)["address_kind"],"segment-relative-unrelocated")
            extract_code(p,q,"code",0,4)
            self.assertEqual(q.read_bytes(),b"CODE")
            with self.assertRaises(ValueError): extract_code(p,q,"data",0,4)
            p=Path(d)/"a.dol"; h=bytearray(256)
            for off,v in ((0,256),(0x48,0x80000000),(0x90,4),(0xe0,0x80000000)):
                struct.pack_into(">I",h,off,v)
            p.write_bytes(h+b"DOL!")
            self.assertEqual(image_map(p)["segments"][0]["name"],"text-0")
    def test_pe(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.exe"; h=bytearray(0x200)
            h[:2]=b"MZ"; struct.pack_into("<I",h,60,0x80)
            h[0x80:0x84]=b"PE\0\0"
            struct.pack_into("<HHIIIHH",h,0x84,0x8664,1,0,0,0,112,0)
            opt=0x98; struct.pack_into("<H",h,opt,0x20b)
            struct.pack_into("<I",h,opt+16,0x1000)
            struct.pack_into("<Q",h,opt+24,0x140000000)
            s=opt+112; h[s:s+5]=b".text"
            struct.pack_into("<4I",h,s+8,4,0x1000,4,0x200)
            struct.pack_into("<I",h,s+36,0x60000000)
            p.write_bytes(h+b"CODE")
            self.assertEqual(image_map(p)["entry"],0x140001000)

class RetroTests(unittest.TestCase):
    def test_generated_code(self):
        cc=shutil.which("cc")
        if not cc: self.skipTest("No C compiler")
        # LD A,255; ADD A,1; ADC A,0; DEC A; CP 0; LD B,A
        gb=bytes.fromhex("3effc601ce003dfe0047")
        # MOVS r0,255; ADDS r0,1; SUBS r0,1; CMP r0,255; MOV r8,r0
        th=struct.pack("<5H",0x20ff,0x3001,0x3801,0x28ff,0x4680)
        source=emit_c(gb,"sm83")+emit_c(th,"thumb")+"""
int main(void) {
    uint8_t g[9]={0}; uint32_t t[17]={0};
    pp_sm83_block(g); pp_thumb_block(t);
    return !(g[7]==0 && g[0]==0 && g[8]==0xc0 &&
             t[0]==255 && t[8]==255 && t[16]==UINT32_C(0x60000000));
}
"""
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.c"; e=Path(d)/"a"; p.write_text(source)
            subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror",str(p),"-o",str(e)],check=True)
            subprocess.run([str(e)],check=True)
    def test_rejects(self):
        for isa,code in (("sm83",b"\x76"),("sm83",b"\x3e"),("sm83",b"\x7e"),("thumb",b"\x00\xe0"),("thumb",b"\x00")):
            with self.assertRaises(ValueError): emit_c(code,isa)

class AdditionalContainerTests(unittest.TestCase):
    def test_xbe(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.xbe"; q=Path(d)/"code"; h=bytearray(0x200)
            h[:4]=b"XBEH"
            struct.pack_into("<4I",h,0x104,0x10000,0x200,0x2000,0x178)
            struct.pack_into("<2I",h,0x11c,1,0x10178)
            struct.pack_into("<5I",h,0x178,4,0x11000,8,0x200,4)
            p.write_bytes(h+b"CODE")
            self.assertEqual(image_map(p)["architecture"],"x86")
            extract_code(p,q,"section-0",0,4)
            self.assertEqual(q.read_bytes(),b"CODE")
    def test_nso(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.nso"; q=Path(d)/"code"; h=bytearray(0x100)
            h[:4]=b"NSO0"
            struct.pack_into("<3I",h,0x10,0x100,0,4)
            struct.pack_into("<I",h,0x60,4)
            p.write_bytes(h+b"CODE")
            self.assertEqual(image_map(p)["segments"][0]["decoded_bytes"],4)
            extract_code(p,q,"text",0,4)
            struct.pack_into("<I",h,12,1)
            p.write_bytes(h+b"CODE")
            with self.assertRaises(ValueError): extract_code(p,q,"text",0,4)
    def test_nro_and_pbp(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.nro"; h=bytearray(0x80)
            h[0x10:0x14]=b"NRO0"
            struct.pack_into("<I",h,0x18,0x84)
            struct.pack_into("<2I",h,0x20,0,0x84)
            p.write_bytes(h+b"CODE")
            self.assertEqual(image_map(p)["format"],"NRO")
            p=Path(d)/"a.pbp"
            p.write_bytes(b"\x00PBP"+struct.pack("<9I",0x10000,*([40]*7),44)+b"CODE")
            self.assertEqual(image_map(p)["segments"][0]["name"],"DATA.PSP")
            with self.assertRaises(ValueError): extract_code(p,Path(d)/"code","DATA.PSP",0,4)
