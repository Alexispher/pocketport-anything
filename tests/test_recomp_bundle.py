import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec=importlib.util.spec_from_file_location("recomp_bundle",Path(__file__).resolve().parents[1]/"scripts"/"recomp_bundle.py")
adapter=importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)

class RecompBundleTests(unittest.TestCase):
    def test_n64_and_xenon_contracts(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            tool=root/"tool"; tool.write_bytes(b"fixture")
            inp=root/"game"; inp.write_bytes(b"owned fixture")
            conf=root/"template"; conf.write_text("output = @OUTPUT@\ninput = @INPUT@\n")
            context=root/"context.h"; context.write_text("/* fixture */")
            for mode in ("n64","xenon"):
                out=root/(mode+".zip")
                def fake(argv,cwd,**kw):
                    self.assertEqual(Path(argv[0]),tool)
                    text=Path(argv[1]).read_text()
                    self.assertIn(str(inp),text)
                    self.assertEqual(len(argv),2 if mode=="n64" else 3)
                    (cwd/"generated"/"fixture.c").write_text("int f(void){return 42;}")
                with patch.object(adapter.subprocess,"run",side_effect=fake):
                    result=adapter.run(mode,out,trusted=True,tool=tool,config=conf,bindings=[("INPUT",inp)],context=context if mode=="xenon" else None)
                self.assertEqual(result["files"],1)
                with zipfile.ZipFile(out) as z:
                    self.assertEqual(z.namelist(),["fixture.c"])
            with self.assertRaises(ValueError): adapter.run("n64",root/"blocked.zip")
            with self.assertRaises(ValueError): adapter.render_template(conf,root,[])
    def test_ps3_contract(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); elf=root/"EBOOT.ELF"; elf.write_bytes(b"fixture")
            loader=root/"loader.py"; loader.write_text("# fixture")
            lifter=root/"lifter.py"; lifter.write_text("# fixture")
            out=root/"ps3.zip"
            def fake(argv,cwd,**kw):
                if Path(argv[1])==loader:
                    p=Path(argv[-1])
                    for name in ("EBOOT.functions.json","EBOOT.imports.json"):
                        (p/name).write_text("[]")
                else:
                    self.assertIn("--hle-stubs",argv)
                    (Path(argv[-1])/"ppu_recomp_000.cpp").write_text("int f(){return 42;}")
            with patch.object(adapter.subprocess,"run",side_effect=fake):
                adapter.run("ps3",out,trusted=True,elf=elf,loader=loader,lifter=lifter)
            with zipfile.ZipFile(out) as z:
                self.assertEqual(z.namelist(),["ppu_recomp_000.cpp"])
    def test_missing_output_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); gen=root/"generated"; gen.mkdir()
            out=root/"bundle.zip"
            with self.assertRaises(ValueError): adapter.bundle(gen,out)
            (gen/"fixture.c").write_text("int f(void){return 1;}")
            adapter.bundle(gen,out)
            with self.assertRaises(FileExistsError): adapter.bundle(gen,out)
