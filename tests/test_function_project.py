import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from pocketport import function_project as fp

FIXTURES=[("arm64","0000018b c0035fd6"),("x86-64","488d0437 c3"),
          ("mips32","00851021 03e00008 00000000")]
class FunctionProjectTests(unittest.TestCase):
    def test_end_to_end_cli_three_isa(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for isa,code in FIXTURES:
                src=root/(isa+".bin");src.write_bytes(bytes.fromhex(code))
                project=root/isa
                cmd=[sys.executable,"-m","pocketport"]
                report=json.loads(subprocess.check_output(cmd+["lift-function",str(src),"--isa",isa,"--out",str(root/(isa+".c"))]))
                self.assertEqual(report["graph"]["isa"],isa)
                subprocess.run(cmd+["function-project",str(src),"--out",str(project),"--isa",isa,
                                    "--arg","19","--arg","23","--expect","42"],check=True,capture_output=True)
                evidence=json.loads(subprocess.check_output(cmd+["function-build",str(project),"--execute-trusted-build"]))
                self.assertEqual(evidence["status"],"host-executed")
                self.assertIn("result=42", (project/"host-build.log").read_text())
                self.assertEqual(evidence["sha256"],fp.file_hash(project/"function-host"))
                (project/"inputs.h").write_text("tampered")
                with self.assertRaisesRegex(ValueError,"hash mismatch"):
                    fp.build(project,trusted=True)

    def test_ram_image_expected_result_and_reject_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            code=root/"code";code.write_bytes(bytes.fromhex("488b07 c3"))
            img=root/"image";img.write_bytes(struct.pack("<Q",42))
            p=root/"project"
            fp.create(code,p,isa="x86-64",image=img,args=[0x8000],expected=42)
            self.assertEqual(fp.build(p,trusted=True)["returncode"],0)
            with self.assertRaises(ValueError): fp.build(p)
            with self.assertRaises(FileExistsError): fp.create(code,p,isa="x86-64")
            with self.assertRaises(ValueError): fp.create(code,root/"bad",isa="x86-64",steps=0)
            self.assertEqual((Path(__file__).resolve().parents[1]/"templates/3ds-homebrew/function/runner.c").read_bytes(),
                             Path(fp.__file__).with_name("function_runner.c").read_bytes())
