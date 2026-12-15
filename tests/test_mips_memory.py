import ctypes as C
import os
from pathlib import Path
import random
import shutil
import struct
import subprocess
import tempfile
import unittest
from pocketport.mips_memory import lift_memory


class State(C.Structure):
    _fields_=[('r',C.c_uint32*32)]+[(k,C.c_uint32) for k in ('pc','pending_reg','pending_value','delay','next','stopped')]


def ins(op,rs,rt,imm):
    return op<<26 | rs<<21 | rt<<16 | (imm&65535)


@unittest.skipUnless(shutil.which('cc') and os.name!='nt','POSIX host C compiler required')
class MemoryTests(unittest.TestCase):
    def compile(self,words,endian='little'):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        p=Path(t.name); src=p/'block.c'; lib=p/'block.so'
        src.write_text(lift_memory(struct.pack(('<' if endian=='little' else '>')+'I'*len(words),*words),endian))
        subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-fsanitize=undefined','-shared','-fPIC',str(src),'-o',str(lib)],check=True,timeout=30)
        dll=C.CDLL(str(lib)); f=dll.pp_mips_memory
        f.argtypes=[C.POINTER(State),C.POINTER(C.c_uint8),C.c_size_t,C.c_uint32,C.c_uint32]; f.restype=C.c_int
        return f

    def test_load_delay_and_store(self):
        # LW r2; ADDIU r3,r2,1 sees old r2; SW r2; JR; NOP
        words=[ins(35,1,2,0),ins(9,2,3,1),ins(43,1,2,4),0x03e00008,0]
        for endian in ('little','big'):
            f=self.compile(words,endian); s=State(); s.r[1]=0x1000; s.r[2]=7
            ram=(C.c_uint8*8)(*list((0x12345678).to_bytes(4,endian)))
            self.assertEqual(f(C.byref(s),ram,8,0x1000,1),1)
            self.assertEqual((s.r[2],s.pending_reg,s.pc),(7,2,1))
            self.assertEqual(f(C.byref(s),ram,8,0x1000,10),0)
            self.assertEqual((s.r[2],s.r[3]),(0x12345678,8))
            self.assertEqual(bytes(ram[:4]),bytes(ram[4:]))

    def test_overwrite_and_sign_extension(self):
        f=self.compile([ins(32,1,2,0),ins(9,0,2,9),ins(33,1,3,2),0,0x03e00008,0])
        s=State(); ram=(C.c_uint8*4)(128,0,0,128)
        self.assertEqual(f(C.byref(s),ram,4,0,20),0)
        self.assertEqual((s.r[2],s.r[3]),(9,0xffff8000))

    def test_consecutive_load_same_register(self):
        f=self.compile([ins(35,1,2,0),ins(35,1,2,4),ins(9,2,3,0),0x03e00008,0])
        s=State(); s.r[2]=99; ram=(C.c_uint8*8)(1,0,0,0,2,0,0,0)
        self.assertEqual(f(C.byref(s),ram,8,0,10),0)
        self.assertEqual((s.r[2],s.r[3]),(2,99))

    def test_branch_slot_resume_and_fault(self):
        # BEQ r0,r0,target word 3; SW in delay slot; skipped addiu; JR; NOP
        f=self.compile([ins(4,0,0,2),ins(43,1,2,0),ins(9,0,3,9),0x03e00008,0])
        s=State(); s.r[1]=1; s.r[2]=0x1234; ram=(C.c_uint8*8)()
        self.assertEqual(f(C.byref(s),ram,8,0,1),1)
        self.assertEqual((s.pc,s.delay,s.next),(1,1,3))
        self.assertEqual(f(C.byref(s),ram,8,0,10),3)
        self.assertEqual((s.pc,s.delay,bytes(ram)),(1,1,b'\0'*8))
        s.r[1]=4
        self.assertEqual(f(C.byref(s),ram,8,0,10),0)
        self.assertEqual(s.r[3],0); self.assertEqual(bytes(ram[4:]),b'\x34\x12\0\0')

    def test_random_arithmetic(self):
        f=self.compile([ins(9,1,2,-123),ins(10,2,3,0),ins(11,2,4,-1),0x03e00008,0]); rng=random.Random(42)
        for a in [0,1,0xffffffff,0x80000000]+[rng.getrandbits(32) for _ in range(200)]:
            s=State(); s.r[1]=a
            self.assertEqual(f(C.byref(s),None,0,0,10),0)
            v=(a-123)&0xffffffff
            self.assertEqual((s.r[2],s.r[3],s.r[4]),(v,int(v>=0x80000000),int(v<0xffffffff)))

    def test_bounds_and_zero_register(self):
        f=self.compile([ins(35,1,0,0),0,0x03e00008,0]); s=State(); ram=(C.c_uint8*4)(1,2,3,4); s.r[1]=4
        self.assertEqual(f(C.byref(s),ram,4,0,10),3); self.assertEqual(s.pc,0)
        s.r[1]=0; s.r[0]=42
        self.assertEqual(f(C.byref(s),ram,4,0,10),0); self.assertEqual(s.r[0],0)


class RejectTests(unittest.TestCase):
    def test_unknown_and_bad_branch(self):
        for words in [(0xffffffff,), (0x03e00008,), (ins(4,0,0,-2),0,0x03e00008,0)]:
            with self.assertRaises(ValueError): lift_memory(struct.pack('<'+'I'*len(words),*words),'little')
