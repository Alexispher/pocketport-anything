import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from pocketport.scene_integrity import audit_pack, compare_events


class SceneIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.file = self.root / "floor.bin"
        self.file.write_bytes(b"CL01abc")
        self.contract = {"schema":1,"pack_abi":"1","formats":{"collision":{"format":"cl","versions":[1],"magic_hex":"434c3031"}},"required":{"floor":"collision"}}
        self.manifest = {"schema":1,"pack_abi":"1","assets":{"floor":{"path":"floor.bin","role":"collision","format":"cl","version":1,"size":7,"sha256":hashlib.sha256(b"CL01abc").hexdigest()}}}

    def write(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf8")
        return path

    def audit(self):
        return audit_pack(self.write("contract.json",self.contract),self.write("manifest.json",self.manifest),self.root)

    def codes(self):
        return {x["code"] for x in self.audit()["findings"]}

    def test_valid(self):
        self.assertEqual(self.audit()["returncode"],0)

    def test_wrong_abi_and_parser(self):
        self.manifest["pack_abi"]="2"
        self.manifest["assets"]["floor"]["version"]=2
        self.assertEqual(self.codes(),{"pack_abi_mismatch","format_mismatch"})

    def test_missing_collision(self):
        self.manifest["assets"]={}
        self.assertEqual(self.codes(),{"missing_required_asset"})

    def test_corruption(self):
        self.file.write_bytes(b"NO01abc")
        self.assertEqual(self.codes(),{"header_mismatch","integrity_mismatch"})

    def test_truncated(self):
        self.file.write_bytes(b"x")
        self.assertEqual(self.codes(),{"size_mismatch"})

    def test_escape(self):
        self.manifest["assets"]["floor"]["path"]="../floor.bin"
        self.assertEqual(self.codes(),{"asset_unavailable"})

    def test_symlink(self):
        (self.root/"alias").symlink_to(self.file)
        self.manifest["assets"]["floor"]["path"]="alias"
        self.assertEqual(self.codes(),{"asset_unavailable"})

    def test_trace(self):
        a={"schema":1,"scenario":"test","events":[{"id":"enter","at_ms":0,"value":True},{"id":"music","at_ms":10,"value":"track"},{"id":"unlock","at_ms":20,"value":True}]}
        b={"schema":1,"scenario":"test","events":[{"id":"unlock","at_ms":0,"value":False},{"id":"enter","at_ms":3,"value":True}]}
        p=self.write("a.json",a); q=self.write("b.json",b)
        self.assertEqual(compare_events(p,p)["returncode"],0)
        self.assertEqual({x["code"] for x in compare_events(p,q,5)["findings"]},
                         {"missing_event","value_mismatch","timing_mismatch","event_order_mismatch"})

    def test_duplicate_trace_id(self):
        a={"schema":1,"scenario":"test","events":[{"id":"a","at_ms":0,"value":True}]*2}
        p=self.write("trace.json",a)
        with self.assertRaises(ValueError): compare_events(p,p)

    @unittest.skipUnless(shutil.which("cc"),"C compiler unavailable")
    def test_native_gate(self):
        root=Path(__file__).resolve().parents[1]
        core=root/"runtime/core"
        exe=self.root/"gate"
        subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-fsanitize=undefined",
                        "-I",str(core),str(root/"tests/native/test_scene_gate.c"),
                        str(core/"pp_scene_gate.c"),"-o",str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
