import ctypes
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from pocketport.mips_lift import lift


def code(*words):
    return struct.pack('<' + 'I'*len(words), *words)


class LiftTests(unittest.TestCase):
    def test_reject(self):
        for words in [(0x8c220000,), (0x03e00008,), (0x10000001, 0x10000000, 0),
                      (0x1000ffff, 0x03e00008, 0)]:
            with self.assertRaises(ValueError):
                lift(code(*words))

    def test_endian(self):
        words = (0x03e00008, 0x24020007)
        self.assertEqual(lift(code(*words)), lift(struct.pack('>II', *words), 'big'))

    @unittest.skipUnless(shutil.which('cc') and os.name != 'nt', 'POSIX C compiler required')
    def test_native(self):
        # addiu r2,r0,3; addiu r2,r2,-1; bne r2,r0,-2; addiu r3,r3,1; jr ra; sra r4,r5,31
        raw = code(0x24020003,0x2442ffff,0x1440fffe,0x24630001,0x03e00008,0x000527c3)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); c=p/'lift.c'; so=p/'lift.so'; c.write_text(lift(raw))
            subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-shared','-fPIC',str(c),'-o',str(so)],check=True,timeout=30)
            fn=ctypes.CDLL(str(so)).pp_mips_block
            fn.argtypes=[ctypes.POINTER(ctypes.c_uint32),ctypes.POINTER(ctypes.c_uint32),ctypes.c_uint32]
            fn.restype=ctypes.c_int
            r=(ctypes.c_uint32*32)(); r[0]=42; r[5]=0x80000000; pc=ctypes.c_uint32(0)
            self.assertEqual(fn(r,ctypes.byref(pc),3),1)
            self.assertEqual((pc.value,r[2],r[3],r[0]),(2,2,0,0))
            self.assertEqual(fn(r,ctypes.byref(pc),50),0)
            self.assertEqual((r[2],r[3],r[4]),(0,3,0xffffffff))

    @unittest.skipUnless(shutil.which('cc'), 'C compiler required')
    def test_draw(self):
        root=Path(__file__).resolve().parents[1]; core=root/'runtime'/'core'
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); c=p/'draw.c'; exe=p/'draw'
            c.write_text('''#include "pp_draw.h"
#include <assert.h>
#include <math.h>
int main(void) {
PPVertex v[3]={{.x=1,.a=1},{.x=2,.a=1},{.x=3,.a=1}}, out[3]={{.x=9}};
uint16_t idx[]={2,0,1};
assert(!pp_draw_expand(v,3,idx,3,out,2) && out[0].x==9);
idx[2]=3; assert(!pp_draw_expand(v,3,idx,3,out,3) && out[0].x==9);
idx[2]=1; v[1].u=NAN; assert(!pp_draw_expand(v,3,idx,3,out,3)); v[1].u=0;
assert(pp_draw_expand(v,3,idx,3,out,3));
assert(out[0].x==3 && out[1].x==1 && out[2].x==2); return 0;
}''')
            subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-I',str(core),str(c),str(core/'pp_draw.c'),'-o',str(exe)],check=True,timeout=30)
            subprocess.run([str(exe)],check=True,timeout=10)
