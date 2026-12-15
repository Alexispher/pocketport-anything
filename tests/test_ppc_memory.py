import struct
import tempfile
import subprocess
import shutil
from pathlib import Path
import unittest
from pocketport.ppc_block import interpret, emit_c as alu
from pocketport.ppc_memory import emit_c, decode

def d(op,d,a,imm):
    return (op<<26)|(d<<21)|(a<<16)|(imm&65535)

class PPCMemoryTests(unittest.TestCase):
    def test_ppc64_width(self):
        data=struct.pack(">2I",d(14,3,0,-1),d(14,4,3,-1))
        self.assertEqual(interpret(data,[0]*32,64)[3:5],[2**64-1,2**64-2])
        self.assertEqual(interpret(data,[0]*32,32)[3:5],[2**32-1,2**32-2])
    def test_memory_fixture(self):
        cc=shutil.which("cc")
        if not cc: self.skipTest("No C compiler")
        # li r3,-1; stw r3,0(r4); lhz r5,0(r4); lha r6,0(r4);
        # lwz r7,0(r4); lbz r8,3(r4)
        data=struct.pack(">6I",d(14,3,0,-1),d(36,3,4,0),d(40,5,4,0),d(42,6,4,0),d(32,7,4,0),d(34,8,4,3))
        source=emit_c(data,32)+emit_c(data,64)+alu(data[:4],64)+"""
int main(void) {
 uint8_t ram[4]={0}; uint64_t r[32]={0}; uint32_t q[32]={0};
 r[4]=UINT64_C(0x100000000);
 if (pp_ppc64_memory(r,ram,4,r[4])) return 1;
 if (r[5]!=65535 || r[6]!=UINT64_MAX || r[7]!=UINT32_MAX || r[8]!=255) return 2;
 if (ram[0]!=255 || ram[3]!=255) return 3;
 if (pp_ppc64_memory(r,ram,3,r[4])!=-3) return 4;
 r[4]++;
 if (pp_ppc64_memory(r,ram,4,r[4]-1)!=-2) return 5;
 q[4]=0x1000;
 if (pp_ppc32_memory(q,ram,4,q[4]) || q[6]!=UINT32_MAX) return 6;
 pp_ppc64_block(r);
 return r[3]!=UINT64_MAX;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"m.c"; e=Path(tmp)/"m"; p.write_text(source)
            subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror",str(p),"-o",str(e)],check=True)
            subprocess.run([str(e)],check=True)
    def test_rejections(self):
        for code in (0x48000000,d(33,3,4,0),d(58,3,4,0)):
            with self.assertRaises(ValueError): decode(struct.pack(">I",code),64)
