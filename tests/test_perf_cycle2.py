from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from pocketport.mesh_lod import protected,verify
from pocketport.skyrim.nif import Mesh
from pocketport.performance import diagnose
ROOT=Path(__file__).resolve().parents[1]
class CycleTests(unittest.TestCase):
    def test_seams(self):
        v=((0,0,0,0,0,1,0,0),(1,0,0,0,0,1,1,0),(0,1,0,0,0,1,0,1),(0,0,0,0,0,1,.5,.5),(0,-1,0,0,0,1,0,0))
        m=Mesh(v,((0,1,2),(3,4,1)),0,0)
        b,l=protected(m)
        self.assertEqual(l,set(range(5)))
        self.assertEqual(verify(m,[0,1,2,3,4,1],b,l).triangles,m.triangles)
        with self.assertRaises(ValueError): verify(m,[0,1,2],b,l)
    def test_telemetry_ring(self):
        cc=shutil.which("cc")
        if not cc: self.skipTest("No compiler")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.c"; e=Path(d)/"test"; csv=Path(d)/"frames.csv"; core=ROOT/"runtime/core"
            p.write_text("""
#include "pp_telemetry.h"
#include <assert.h>
int main(void) {
 PPFrameSample samples[2]; PPTelemetry t;
 assert(pp_telemetry_init(&t,samples,2,1000)==0);
 PPFrameSample s={10,5,0,0,0,0,PP_T_CPU};
 assert(pp_telemetry_push(&t,&s)==0);
 s.frame=20; assert(pp_telemetry_push(&t,&s)==0);
 s.frame=30; assert(pp_telemetry_push(&t,&s)==0);
 assert(t.dropped==1 && t.count==2);
 return pp_telemetry_csv(&t,stdout)!=0;
}
""")
            subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror","-I",str(core),str(p),str(core/"pp_telemetry.c"),"-o",str(e)],check=True)
            csv.write_bytes(subprocess.check_output([str(e)]))
            self.assertEqual(diagnose(csv)["phases"]["unspecified"]["mean_ms"],25)
