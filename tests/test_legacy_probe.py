import struct
import tempfile
import unittest
from pathlib import Path
from pocketport.legacy_probe import inspect_legacy


class LegacyProbeTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name) / "fixture.bin"

    def test_psx_and_truncation(self):
        h = bytearray(2048)
        h[:8] = b"PS-X EXE"
        struct.pack_into("<4I", h, 16, 0x80010000, 0, 0x80010000, 4)
        self.p.write_bytes(h + b"abcd")
        self.assertEqual(inspect_legacy(self.p)["payload_bytes"], 4)
        self.p.write_bytes(h)
        with self.assertRaises(ValueError):
            inspect_legacy(self.p)

    def test_n64_three_orders(self):
        h = bytearray(64)
        h[:4] = b"\x80\x37\x12\x40"
        struct.pack_into(">I", h, 8, 0x80000400)
        for order, raw in [("big", h), ("byte-swapped", bytes(h[i ^ 1] for i in range(64))),
                           ("word-swapped", bytes(h[i ^ 3] for i in range(64)))]:
            self.p.write_bytes(raw)
            r = inspect_legacy(self.p)
            self.assertEqual((r["byte_order"], r["entry"]), (order, 0x80000400))

    def test_dol_and_bad_entry(self):
        h = bytearray(256)
        for offset, value in [(0, 256), (0x48, 0x80003100), (0x90, 4), (0xe0, 0x80003100)]:
            struct.pack_into(">I", h, offset, value)
        self.p.write_bytes(h + b"abcd")
        self.assertEqual(inspect_legacy(self.p, "dol")["sections"][0]["size"], 4)
        struct.pack_into(">I", h, 0xe0, 0)
        self.p.write_bytes(h + b"abcd")
        with self.assertRaises(ValueError):
            inspect_legacy(self.p, "dol")

    def test_unknown(self):
        self.p.write_bytes(b"not a game")
        with self.assertRaises(ValueError):
            inspect_legacy(self.p)
