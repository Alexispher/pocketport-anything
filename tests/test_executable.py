import json
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import tempfile
import unittest
from pocketport import executable as ex
from pocketport import function_project as fp


def elf(code, machine=183):
    """Two load segments; data BSS extends past bytes on disk."""
    base=0x400000
    h=bytearray(0x2008)
    h[:16]=b"\x7fELF\x02\x01\x01"+bytes(9)
    struct.pack_into("<HHIQQQIHHHHHH",h,16,2,machine,1,base,64,0,0,64,56,2,0,0,0)
    struct.pack_into("<II6Q",h,64,1,5,0x1000,base,base,len(code),len(code),0x1000)
    struct.pack_into("<II6Q",h,120,1,6,0x2000,base+0x1000,base+0x1000,8,32,0x1000)
    h[0x1000:0x1000+len(code)]=code
    struct.pack_into("<Q",h,0x2000,42)
    return h


def pe(code):
    h=bytearray(0x400);h[:2]=b"MZ"
    struct.pack_into("<I",h,60,0x80)
    h[0x80:0x84]=b"PE\0\0"
    struct.pack_into("<HHIIIHH",h,0x84,0x8664,1,0,0,0,240,0x22)
    opt=0x98
    struct.pack_into("<H",h,opt,0x20b)
    struct.pack_into("<I",h,opt+16,0x1000)
    struct.pack_into("<Q",h,opt+24,0x140000000)
    struct.pack_into("<I",h,opt+108,16)
    section=opt+240
    h[section:section+8]=b".text\0\0\0"
    struct.pack_into("<4I",h,section+8,len(code),0x1000,0x200,0x200)
    struct.pack_into("<I",h,section+36,0x60000020)
    h[0x200:0x200+len(code)]=code
    return h


class ExecutableTests(unittest.TestCase):
    def test_arm64_bss_and_reachable_cfg(self):
        # ADRP x1,0x401000; LDR x0,[x1]; B skip; unsupported word;
        # RET. No decoder should examine unreachable bytes.
        code=struct.pack("<5I",0xb0000001,0xf9400020,0x14000002,0xffffffff,0xd65f03c0)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);src=p/"arm.elf";src.write_bytes(elf(code))
            image=ex.load(src)
            self.assertEqual(image.ram[0x1008:0x1020],bytes(24))
            graph=ex.discover(image)
            self.assertEqual([i.pc for i in graph.instructions],[0x400000,0x400004,0x400008,0x400010])
            self.assertEqual(graph.blocks[0].successors,(0x400010,))
            ex.create(src,p/"build",expected=42)
            self.assertEqual(fp.build(p/"build",trusted=True)["status"],"host-executed")

    def test_pe_win64_and_invalid_targets_import(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);src=p/"x.exe";src.write_bytes(pe(bytes.fromhex("488d0411 c3")))
            ex.create(src,p/"build",args=[19,23],expected=42)
            self.assertEqual(fp.build(p/"build",trusted=True)["returncode"],0)
            with self.assertRaises(ValueError):
                ex.discover(ex.load(src),[0x140001001])
            bad=pe(b"\xc3");struct.pack_into("<II",bad,0x98+112+8,0x1000,16)
            src.write_bytes(bad)
            with self.assertRaisesRegex(ValueError,"directory"):
                ex.load(src)

    @unittest.skipUnless(shutil.which("cc") and platform.machine()=="x86_64","native x86 compiler needed")
    def test_linked_elf_calls_loop_and_services(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);asm=p/"sample.S";src=p/"sample.elf"
            asm.write_text("""
.global _start
.text
_start:
    call foo
    cmp $42, %rax
    jne fail
    mov $1, %eax
    mov $16, %edi
    syscall
    mov %rax, %r12
    mov $3, %eax
    xor %edi, %edi
    mov %r12, %rsi
    mov $8, %edx
    syscall
    mov (%r12), %rax
    ret
fail:
    xor %eax, %eax
    ret
foo:
    mov $6, %ecx
    xor %eax, %eax
loop:
    add $7, %eax
    dec %ecx
    jne loop
    ret
.data
.quad 1234
""")
            subprocess.run(["cc","-nostdlib","-static","-no-pie","-Wl,--build-id=none","-o",str(src),str(asm)],check=True)
            asset=p/"asset";asset.write_bytes(struct.pack("<Q",42))
            with self.assertRaises(ValueError): ex.create(src,p/"denied")
            outcome=ex.create(src,p/"build",services=True,asset=asset,expected=42)
            self.assertTrue(outcome["manifest"]["services"])
            self.assertGreater(len(json.loads((p/"build/graph.json").read_text())["blocks"]),3)
            self.assertEqual(fp.build(p/"build",trusted=True)["status"],"host-executed")
            self.assertIn("result=42",(p/"build/host-build.log").read_text())
