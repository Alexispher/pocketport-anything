"""Function-level differential checks. No guest data is executed as host code."""
import ctypes as C
import platform
import random
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from pocketport.function_ir import decode, MASK
from pocketport.function_c import emit

# Paired assembly sources are in examples/function-pipeline.
ARM_SUM = "fd7bbfa9 fd030091 e20300aa 000080d2 a10000b4 434440b8 0004038b 210400f1 a1ffff54 03000094 fd7bc1a8 c0035fd6 000c0091 c0035fd6"
X64_SUM = "554889e531c04885f6740d8b54b7fc488d045048ffce75f3e802000000c9c34883c003c3"
U = C.c_uint64


class State(C.Structure):
    _fields_ = [("r", U * 32), ("pc", U), ("flags", C.c_uint), ("valid", C.c_uint),
                ("fp", U * 32), ("high", U * 32)]


class Machine:
    def __init__(self, root, code, isa, abi):
        self.fn = decode(bytes.fromhex(code), isa, abi)
        src, lib = root/"translated.c", root/"translated.so"
        src.write_text(emit(self.fn))
        subprocess.run(["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-fsanitize=undefined", "-fno-sanitize-recover=all", "-shared",
                        "-fPIC", str(src), "-o", str(lib)], check=True, timeout=30)
        self.dll = C.CDLL(str(lib))
        self.dll.pp64_init.argtypes = [C.POINTER(State), C.c_void_p, C.c_size_t, U,
                                        C.POINTER(U), C.c_size_t]
        self.dll.pp64_run.argtypes = [C.POINTER(State), C.c_void_p, C.c_size_t, U, C.c_uint32]

    def start(self, *args):
        self.s, self.ram = State(), (C.c_uint8 * 1024)()
        self.args = (C.byref(self.s), self.ram, 1024, 0x8000)
        rc = self.dll.pp64_init(*self.args, (U * len(args))(*args), len(args))
        if rc:
            raise ValueError(rc)
        return self

    def run(self, budget=500):
        return self.dll.pp64_run(*self.args, budget)


class FunctionTests(unittest.TestCase):
    def machine(self, code, isa="arm64", abi=None):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        return Machine(Path(t.name), code, isa, abi)

    def test_cfg_stack_loop_store_and_resume(self):
        for isa, code in (("arm64", ARM_SUM), ("x86-64", X64_SUM)):
            m = self.machine(code, isa)
            self.assertGreaterEqual(len(m.fn.blocks), 5)
            self.assertTrue(any(b.start in b.successors for b in m.fn.blocks))
            rng = random.Random(2026)
            for n in range(32):
                m.start(0x8000, n)
                a = [rng.getrandbits(32) for _ in range(n)]
                struct.pack_into(f"<{n}I", m.ram, 0, *a)
                for _ in range(200):
                    rc = m.run(2)
                    if rc != 1:
                        break
                self.assertEqual(rc, 0)
                self.assertEqual(m.s.r[0], 2*sum(a)+3)
                self.assertEqual(m.run(0), 0)
                self.assertEqual(m.s.r[31 if isa == "arm64" else 4], 0x8400)

    def test_arm_indexed_store_load_nzcv(self):
        m = self.machine("017822f8 037862f8 640002ab e5779f1a e6379f1a a5f87fd3 a00006aa c0035fd6")
        for x, y in ((MASK, 1), (MASK >> 1, 1), (12, 4), (1<<63, 4), (0, 0)):
            self.assertEqual(m.start(0x8000, x, y).run(), 0)
            z = (x + y) & MASK
            vf = ((x ^ z) & (y ^ z)) >> 63
            cf = int(x+y > MASK)
            expected = (z >> 63)*8 + (z == 0)*4 + cf*2 + vf
            self.assertEqual(m.s.flags, expected)
            self.assertEqual(m.s.r[0], vf*2+cf)
            self.assertEqual(struct.unpack_from("<Q", m.ram, y*8)[0], x)

    def test_arm_indirect_call_and_rotate(self):
        m = self.machine("e9031eaa 8a000010 40013fd6 fe0309aa c0035fd6 002cc19a 001c4092 000c42ca c0035fd6")
        x = 0xf01d23450789abce
        for k in range(130):
            self.assertEqual(m.start(x, k, x).run(), 0)
            r = k & 63
            self.assertEqual(m.s.r[0], (((x >> r) | (x << (64-r))) & 255) ^ (x >> 3))

    def test_arm_writeback_signed_madd(self):
        m = self.machine("01fc1f38 03148038 02040079 04048079 8014039b 00fc4393 c0035fd6")
        self.assertEqual(m.start(0x8001, -7, 12, 0, 0, 1).run(), 0)
        self.assertEqual(m.s.r[0], ((-7*12+1) >> 3) & MASK)
        self.assertEqual(bytes(m.ram[:5]), b"\xf9\x00\x00\x0c\x00")
        m.start(0x8000, 5, 10)
        self.assertEqual(m.run(), 3)
        self.assertEqual((m.s.pc, m.s.r[0]), (0x1000, 0x8000))

    def test_fault_does_not_retire_partial_pair(self):
        m = self.machine("200800a9 c0035fd6")  # stp x0,x2,[x1]
        self.assertEqual(m.start(123, 0x83f8, 456).run(), 3)
        self.assertEqual(bytes(m.ram), bytes(1024))
        self.assertEqual(m.s.pc, 0x1000)

    def test_x64_indirect_call_and_invalid_trampoline(self):
        m = self.machine("488d0503000000 ffd0 c3 488d4701 c3", "x86-64")
        self.assertEqual(m.start(41).run(), 0)
        self.assertEqual(m.s.r[0], 42)
        m.start()
        self.assertEqual(m.run(1), 1)
        m.s.r[0] = 0x1001
        before = (m.s.pc, m.s.r[4], bytes(m.ram))
        self.assertEqual(m.run(), 2)
        self.assertEqual((m.s.pc, m.s.r[4], bytes(m.ram)), before)

    def test_x64_shift_flags_parity_and_undefined_condition(self):
        m = self.machine("4889f8 4889f1 48d3e0 7001 c3 48f7d0 c3", "x86-64")
        self.assertEqual(m.start(1 << 62, 1).run(), 0)
        self.assertEqual(m.s.r[0], MASK >> 1)
        self.assertEqual(m.start(1, 2).run(), 5)
        p = self.machine("85ff 7a03 31c0 c3 b801000000 c3", "x86-64")
        for x in range(256):
            self.assertEqual(p.start(x).run(), 0)
            self.assertEqual(p.s.r[0], int(x.bit_count() % 2 == 0))

    def test_abi_register_and_stack_arguments(self):
        for code, isa, abi, index in [
            ("e00340f9 c0035fd6", "arm64", "aapcs64", 8),
            ("488b442408 c3", "x86-64", "sysv", 6),
            ("488b442428 c3", "x86-64", "win64", 4)]:
            m = self.machine(code, isa, abi)
            self.assertEqual(m.start(*range(1, 12)).run(), 0)
            self.assertEqual(m.s.r[0], index + 1)
            self.assertRaises(ValueError, m.start, *range(33))

    def test_float32_memory_arithmetic_ordering(self):
        for code, isa in [
            ("000040bd 010440bd 0208211e 4228211e 020800bd 4020201e e0d79f1a c0035fd6", "arm64"),
            ("f30f1007 f30f594704 f30f584704 f30f114708 0f2e07 b800000000 7605 b801000000 c3", "x86-64")]:
            m = self.machine(code, isa)
            for a,b in [(2.,3.),(-6.,2.),(5.,0.),(1.,0.5)]:
                m.start(0x8000)
                struct.pack_into("<ff",m.ram,0,a,b)
                self.assertEqual(m.run(),0)
                self.assertEqual(bytes(m.ram[8:12]), struct.pack("<f",a*b+b))
                self.assertEqual(m.s.r[0],int(a*b+b > a))

    def test_float64_register_bits_and_division_guard(self):
        bits = lambda d: struct.unpack("<Q",struct.pack("<d",d))[0]
        for code, isa in [
            ("0000679e 2100679e 0218611e 4238611e 4000669e c0035fd6", "arm64"),
            ("66480f6ec7 66480f6ece f20f5ec1 f20f5cc1 66480f7ec0 c3", "x86-64")]:
            m = self.machine(code,isa)
            self.assertEqual(m.start(bits(7.),bits(2.)).run(),0)
            self.assertEqual(m.s.r[0],bits(1.5))
            self.assertEqual(m.start(bits(7.),bits(0.)).run(),6)

    def test_jump_tables_arm64_and_x64(self):
        for code, isa, dest in [
            ("027861f8 40001fd6 200080d2 c0035fd6 400080d2 c0035fd6", "arm64", [8,16]),
            ("ff24f7 b801000000 c3 b802000000 c3", "x86-64", [3,9])]:
            m = self.machine(code,isa)
            for idx in range(3):
                m.start(0x8000,idx)
                struct.pack_into("<3Q",m.ram,0,0x1000+dest[0],0x1000+dest[1],0x1001)
                self.assertEqual(m.run(),0 if idx<2 else 2)
                if idx<2:
                    self.assertEqual(m.s.r[0],idx+1)

    def test_budget_and_strict_rejection(self):
        for code, isa in [("00000014", "arm64"), ("ebfe", "x86-64")]:
            m = self.machine(code, isa).start()
            self.assertEqual(m.run(30), 1)
            self.assertEqual(m.s.pc, 0x1000)
        for data in ["", "480f", "ebff c3", "eb10 c3", "488b04", "e800000000",
                     "0f05 c3", "ff", "90", "90"*4096+"c3"]:
            with self.assertRaises(ValueError):
                decode(bytes.fromhex(data), "x86-64")
        for data in ["00000000", "20000014", "c0035f", "1f2003d5"]:
            with self.assertRaises(ValueError):
                decode(bytes.fromhex(data), "arm64")
        with self.assertRaises(ValueError):
            decode(bytes.fromhex("c3"), "x86-64", "aapcs64")

    @unittest.skipUnless(platform.machine() in ("x86_64", "AMD64") and shutil.which("objcopy"),
                         "requires native x86-64 and objcopy")
    def test_real_x64_compiler_differential(self):
        rng = random.Random(64)
        for abi, attr in (("sysv", ""), ("win64", "__attribute__((ms_abi))")):
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp)
                (p/"mix.c").write_text(f"""
#include <stdint.h>
{attr} uint64_t mix(uint64_t x,uint64_t y) {{
    uint64_t z=(x+y)*13u;
    return (z ^ (z>>17)) + (x<<7) - (y>>5);
}}
""")
                subprocess.run(["cc","-O2","-fcf-protection=none","-fno-stack-protector",
                                "-c","mix.c","-o","mix.o"], cwd=p, check=True)
                subprocess.run(["objcopy","-O","binary","-j",".text","mix.o","mix.bin"], cwd=p, check=True)
                (p/"bridge.c").write_text(f"""
#include <stdint.h>
{attr} uint64_t mix(uint64_t,uint64_t);
uint64_t run(uint64_t x,uint64_t y) {{ return mix(x,y); }}
""")
                subprocess.run(["cc","-shared","-fPIC","mix.o","bridge.c","-o","native.so"], cwd=p, check=True)
                native = C.CDLL(str(p/"native.so")).run
                native.argtypes, native.restype = [U,U], U
                m = self.machine((p/"mix.bin").read_bytes().hex(), "x86-64", abi)
                for _ in range(512):
                    x,y = rng.getrandbits(64),rng.getrandbits(64)
                    self.assertEqual(m.start(x,y).run(), 0)
                    self.assertEqual(m.s.r[0], native(x,y))

    def test_arm_extended_operands_division_and_carry(self):
        import struct
        def words(*w):
            return struct.pack("<"+"I"*len(w), *w).hex()
        m = self.machine(words(0x8b21c800,0x9ac20c00,0xd65f03c0))
        for x,y,z,expected in [(20,-3,2,4), (20,-3,-2,-4), (0,0,0,0),
                                (1<<63,0,-1,1<<63)]:
            self.assertEqual(m.start(x,y,z).run(),0)
            self.assertEqual(m.s.r[0],expected&MASK)
        # adds x2,x0,x1; adc x0,x2,x1; ret
        m = self.machine(words(0xab010002,0x9a010040,0xd65f03c0))
        self.assertEqual(m.start(MASK,1).run(),0)
        self.assertEqual(m.s.r[0],2)
        # sbcs x0,x0,x1 after subs x2,x0,x1
        m = self.machine(words(0xeb010002,0xfa010000,0xd65f03c0))
        self.assertEqual(m.start(0,0).run(),0)
        self.assertEqual(m.s.r[0],0)
        self.assertEqual(m.start(0,1).run(),0)
        self.assertEqual(m.s.r[0],MASK-1)
        self.assertEqual(m.s.flags & 2,0)
        # LDR x0, literal guest address at PC+0x7000.
        m = self.machine(words(0x58038000,0xd65f03c0))
        m.start()
        struct.pack_into("<Q",m.ram,0,0xfedcba9876543210)
        self.assertEqual(m.run(),0)
        self.assertEqual(m.s.r[0],0xfedcba9876543210)

    def test_x64_partial_registers_flags_and_carry(self):
        # mov rax,rdi; mov ah,0xaa; add al,1; setc dl; movzx edx,dl;
        # mov [rsi],ax; adc rax,rdx; ret
        m=self.machine("4889f8 b4aa 0401 0f92c2 0fb6d2 668906 4811d0 c3","x86-64")
        for x in [0,255,254,MASK,0x12345678901234ff]:
            self.assertEqual(m.start(x,0x8000).run(),0)
            low=(x+1)&255
            value=(x&~65535)|0xaa00|low
            carry=int(low==0)
            self.assertEqual(bytes(m.ram[:2]),struct.pack("<H",value&65535))
            self.assertEqual(m.s.r[0],(value+2*carry)&MASK)
        # mov ax,0x1234; mov ah,0x80; movsx eax,ah; ret
        m=self.machine("66b83412 b480 0fbec4 c3","x86-64")
        self.assertEqual(m.start().run(),0)
        self.assertEqual(m.s.r[0],0xffffff80)
        # add rdi,rsi; sbb rax,rax; ret
        m=self.machine("4801f7 4819c0 c3","x86-64")
        for a,b in [(MASK,1),(1,2),(MASK,MASK)]:
            self.assertEqual(m.start(a,b).run(),0)
            self.assertEqual(m.s.r[0],MASK if a+b>MASK else 0)
