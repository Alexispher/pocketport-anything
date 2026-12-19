"""Host contract tests for bounded-memory native pack reads."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from pocketport.resource_pack import build_pack


@unittest.skipUnless(shutil.which("cc"), "host C compiler unavailable")
class NativePackRangeTests(unittest.TestCase):
    def test_range_boundaries_and_integrity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload = bytes((i * 37 + 11) % 256 for i in range(65539))
            (root / "asset.bin").write_bytes(payload)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"resources": [
                {"id": 1, "path": "asset.bin"}, {"id": 7, "path": "asset.bin"}
            ]}), encoding="utf-8")
            pack = root / "pack.ppp"
            build_pack(manifest, pack)
            core = Path(__file__).resolve().parents[1] / "runtime" / "core"
            source = root / "range.c"
            source.write_text(r'''#include "pp_pack.h"
#include <stdint.h>
#include <string.h>
static int check(PPPack *p, uint32_t offset, size_t n) {
    unsigned char b[1300];
    size_t i;
    memset(b, 0xa5, sizeof b);
    if (!pp_pack_read_range(p, 7, offset, b, n)) return 0;
    for (i = 0; i < n; ++i)
        if (b[i] != (unsigned char)((offset + i) * 37u + 11u)) return 0;
    for (; i < sizeof b; ++i) if (b[i] != 0xa5u) return 0;
    return 1;
}
int main(int argc, char **argv) {
    PPPack p;
    unsigned char b[8];
    FILE *f;
    int result = 0;
    if (argc != 3) return 1;
    f = fopen(argv[1], "rb");
    if (!f) return 2;
    if (!pp_pack_open(&p, f)) result = 3;
    else if (argv[2][0] == 'b') {
        if (pp_pack_read_range(&p, 1, 0, b, 8)) result = 4;
    } else if (!check(&p, 0, 8) || !check(&p, 1000, 1300) ||
               !check(&p, 65531, 8) ||
               pp_pack_read_range(&p, 1, 65538, b, 2) ||
               pp_pack_read_range(&p, 1, UINT32_MAX, b, 1) ||
               pp_pack_read_range(&p, 1, 0, b, (size_t)-1) ||
               pp_pack_read_range(&p, 1, 0, b, 0) ||
               pp_pack_read_range(&p, 1, 0, NULL, 1) ||
               pp_pack_read_range(&p, 99, 0, b, 1)) result = 5;
    fclose(f);
    return result;
}
''', encoding="utf-8")
            exe = root / "range-test"
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                            "-I", str(core), str(source), str(core / "pp_pack.c"),
                            "-o", str(exe)], check=True, timeout=30)
            subprocess.run([str(exe), str(pack), "good"], check=True, timeout=10)
            raw = bytearray(pack.read_bytes())
            raw[-1] ^= 1  # corruption far outside requested first eight bytes
            pack.write_bytes(raw)
            subprocess.run([str(exe), str(pack), "bad"], check=True, timeout=10)
