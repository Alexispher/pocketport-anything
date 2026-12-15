import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from pocketport.resource_pack import build_pack, verify_pack


class ResourcePackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "a").write_bytes(b"hello")
        (self.root / "b").write_bytes(b"hello")
        (self.root / "c").write_bytes(b"world!")
        self.manifest = self.root / "assets.json"
        self.resources = [{"id": 8, "path": "c"}, {"id": 2, "path": "a"}, {"id": 5, "path": "b"}]
        self.write_manifest()
        self.pack = self.root / "assets.ppp"

    def write_manifest(self):
        self.manifest.write_text(json.dumps({"resources": self.resources}), encoding="utf-8")

    def test_roundtrip_dedup_and_determinism(self):
        result = build_pack(self.manifest, self.pack)
        self.assertEqual(result["unique_payloads"], 2)
        self.assertEqual(result["deduplicated_bytes"], 5)
        self.resources.reverse()
        self.write_manifest()
        other = self.root / "other.ppp"
        build_pack(self.manifest, other)
        self.assertEqual(self.pack.read_bytes(), other.read_bytes())
        with self.assertRaises(FileExistsError):
            build_pack(self.manifest, self.pack)

    def test_duplicate_and_traversal_rejected(self):
        self.resources[0]["id"] = 2
        self.write_manifest()
        with self.assertRaises(ValueError):
            build_pack(self.manifest, self.pack)
        self.resources[0] = {"id": 8, "path": "../c"}
        self.write_manifest()
        with self.assertRaises(ValueError):
            build_pack(self.manifest, self.pack)
        self.assertFalse(self.pack.exists())

    def test_corrupt_payload_rejected(self):
        build_pack(self.manifest, self.pack)
        raw = self.pack.read_bytes()
        self.pack.write_bytes(raw[:-1] + b"?")
        with self.assertRaisesRegex(ValueError, "checksum"):
            verify_pack(self.pack)
        self.pack.write_bytes(raw[:-1])
        with self.assertRaises(ValueError):
            verify_pack(self.pack)

    @unittest.skipUnless(shutil.which("cc"), "host C compiler unavailable")
    def test_native_reader_host(self):
        build_pack(self.manifest, self.pack)
        core = Path(__file__).resolve().parents[1] / "runtime" / "core"
        source = self.root / "read.c"
        source.write_text(r'''#include "pp_pack.h"
#include <string.h>
int main(int argc, char **argv) {
    PPPack p; char b[8]; uint32_t n;
    if (argc != 2) return 1;
    FILE *f = fopen(argv[1], "rb");
    if (!f || !pp_pack_open(&p, f) || !pp_pack_size(&p, 5, &n) || n != 5 ||
        !pp_pack_read(&p, 5, b, sizeof b) || memcmp(b, "hello", 5) ||
        pp_pack_read(&p, 8, b, 5) || pp_pack_read(&p, 99, b, sizeof b)) return 2;
    int ok = pp_pack_read(&p, 8, b, sizeof b) && !memcmp(b, "world!", 6);
    fclose(f); return ok ? 0 : 3;
}
''', encoding="utf-8")
        executable = self.root / "reader"
        subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-I", str(core),
                        str(source), str(core / "pp_pack.c"), "-o", str(executable)], check=True, timeout=30)
        subprocess.run([str(executable), str(self.pack)], check=True, timeout=10)
        raw = self.pack.read_bytes()
        self.pack.write_bytes(raw[:-1] + b"?")
        self.assertNotEqual(subprocess.run([str(executable), str(self.pack)], timeout=10).returncode, 0)


if __name__ == "__main__":
    unittest.main()
