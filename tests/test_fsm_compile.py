import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from pocketport.fsm_compile import compile_fsm
class FSMTests(unittest.TestCase):
    def spec(self):
        return {"schema_version":1,"states":["idle","attack"],"events":["hit","done"],"actions":["begin","finish"],
                "transitions":[{"state":"idle","event":"hit","next":"attack","action":"begin"},
                               {"state":"attack","event":"done","next":"idle","action":"finish"}]}
    def test_compile(self):
        code,meta=compile_fsm(self.spec())
        self.assertEqual(meta["transitions"],2)
        cc=shutil.which("cc")
        if not cc: self.skipTest("No C compiler")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.c"; e=Path(d)/"a"
            p.write_text(code+"""
#include <assert.h>
int main(void) {
 uint16_t s=0,a=99;
 assert(pp_fsm_step(&s,1,&a)==-1 && s==0 && a==99);
 assert(pp_fsm_step(&s,0,&a)==0 && s==1 && a==0);
 assert(pp_fsm_step(&s,1,&a)==0 && s==0 && a==1);
 assert(pp_fsm_step(&s,0,&s)==-1 && s==0);
 return 0;
}
""")
            subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror",str(p),"-o",str(e)],check=True)
            subprocess.run([str(e)],check=True)
    def test_reject(self):
        s=self.spec(); s["transitions"].append(s["transitions"][0])
        with self.assertRaises(ValueError): compile_fsm(s)
