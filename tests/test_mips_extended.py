import ctypes as C
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from pocketport.mips_memory import lift_memory

U=C.c_uint32

def ins(op,rs=0,rt=0,imm=0):
    return op<<26 | rs<<21 | rt<<16 | (imm&65535)

def r(rs=0,rt=0,rd=0,fn=0):
    return rs<<21|rt<<16|rd<<11|fn

class State(C.Structure):
    _fields_=[("r",U*32)]+[(x,U) for x in ("pc","pending_reg","pending_value","delay","next","stopped","hi","lo")]+[("fp",U*32),("fcc",U)]

class MipsExtended(unittest.TestCase):
    def run_code(self,words,args=(),endian="big",ram_data=b"",budget=100):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        p=Path(t.name)
        raw=struct.pack((">" if endian=="big" else "<")+"I"*len(words),*words)
        (p/"lift.c").write_text(lift_memory(raw,endian,profile="mips32"))
        subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-O2","-shared","-fPIC","-fsanitize=undefined",str(p/"lift.c"),"-o",str(p/"lift.so")],check=True)
        run=C.CDLL(str(p/"lift.so")).pp_mips_memory
        run.argtypes=[C.POINTER(State),C.c_void_p,C.c_size_t,U,U]
        s=State()
        s.r[31]=0xfffffffc
        for i,a in enumerate(args): s.r[4+i]=a
        ram=(C.c_uint8*256)()
        ram[:len(ram_data)]=ram_data
        self.assertEqual(run(C.byref(s),ram,len(ram),0x8000,budget),0)
        return s,bytes(ram)

    def test_hilo_signed_and_unsigned(self):
        for x,y in [(-7,3),(0x80000000,-1),(4,0),(0xffffffff,0xffffffff)]:
            for fn in (24,25,26,27):
                s,_=self.run_code([r(4,5,fn=fn),r(rd=2,fn=18),r(31,fn=8),r(rd=3,fn=16)],(x,y))
                a,b=x&0xffffffff,y&0xffffffff
                if fn%2==0:
                    a=a-(1<<32) if a>>31 else a
                    b=b-(1<<32) if b>>31 else b
                if fn<26:
                    p=(a*b)&((1<<64)-1); lo,hi=p&0xffffffff,p>>32
                elif not b: lo,hi=(1 if fn==26 and a<0 else -1),a
                else:
                    lo=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1);hi=a-lo*b
                self.assertEqual((s.r[2],s.r[3]),(lo&0xffffffff,hi&0xffffffff))

    def test_likely_load_and_indirect_jump(self):
        # lw t0,0(a0); beql t0,a1, target; addiu v0,zero,5 (annulled if false)
        # jr ra; nop; target: lw t1,4(a0); jr t1; nop; addiu v0,v0,7; jr ra; nop
        code=[ins(35,4,8),ins(20,8,5,3),ins(9,0,2,5),r(31,fn=8),0,
              ins(35,4,9,4),r(9,fn=8),0,ins(9,2,2,7),r(31,fn=8),0]
        for endian in ("little","big"):
            data=struct.pack(("<" if endian=="little" else ">")+"2I",13,0x1020)
            for arg,expected in [(13,12),(12,0)]:
                s,_=self.run_code(code,(0x8000,arg),endian,data)
                self.assertEqual(s.r[2],expected)

    def test_cop1_load_compute_store_and_branch(self):
        # lwc1 f0,0(a0); lwc1 f1,4(a0); mul.s f2,f0,f1;
        # c.lt.s f0,f2; bc1t target; nop; jr ra; nop; swc1 f2,8(a0); jr ra; nop
        code=[ins(49,4,0),ins(49,4,1,4),17<<26|16<<21|1<<16|2<<6|2,
              17<<26|16<<21|2<<16|60,ins(17,8,1,3),0,r(31,fn=8),0,
              ins(57,4,2,8),r(31,fn=8),0]
        s,ram=self.run_code(code,(0x8000,),ram_data=struct.pack(">ff",2.,3.))
        self.assertEqual(s.fcc,1)
        self.assertEqual(struct.unpack_from(">f",ram,8)[0],6.)

    def test_overlay_relocation_jump_and_sign_carry(self):
        from pocketport.mips_relocate import relocate
        for endian in ("big","little"):
            order=">" if endian=="big" else "<"
            code=struct.pack(order+"4I",0x3c020000,0x24420000,0x08000000,0)
            records=[{"kind":"HI16_LO16","offset":0,"lo_offset":4,"value":0x1234ffff},
                     {"kind":"R_MIPS_26","offset":8,"value":0x10000020},
                     {"kind":"R_MIPS_32","offset":12,"value":0xdeadbeef}]
            self.assertEqual(struct.unpack(order+"4I",relocate(code,0x10000000,endian,records)),
                             (0x3c021235,0x2442ffff,0x08000008,0xdeadbeef))
            with self.assertRaises(ValueError):relocate(code,0x20000000,endian,records)
            with self.assertRaises(ValueError):relocate(code,0x10000000,endian,records+records[:1])
