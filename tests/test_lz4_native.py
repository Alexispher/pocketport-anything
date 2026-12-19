import ctypes as C
import random
import subprocess
import tempfile
import unittest
from pathlib import Path
import lz4.block

class NativeLz4(unittest.TestCase):
    def test_native_lz4_differential(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            lib=Path(tmp)/"lz4.so"
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-shared","-fPIC","-O2",
                            str(root/"runtime/core/pp_lz4.c"),"-o",str(lib)],check=True)
            dec=C.CDLL(str(lib)).pp_lz4_decode
            dec.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t]
            rng=random.Random(51)
            for n in (0,1,14,15,16,255,256,4096,65536):
                for data in [b"a"*n, (b"abcd"*n)[:n],rng.randbytes(n)]:
                    packed=lz4.block.compress(data,store_size=False)
                    dst=C.create_string_buffer(n+1)
                    self.assertEqual(dec(packed,len(packed),dst,n),1)
                    self.assertEqual(dst.raw[:n],data)
                    self.assertEqual(dec(packed,len(packed),dst,n+1),0)
            for malformed in (b"",b"\x10",b"\xf0\xff",b"\x00\x00\x00",b"\x10a\x02\x00"):
                dst=C.create_string_buffer(32)
                self.assertEqual(dec(malformed,len(malformed),dst,32),0)
