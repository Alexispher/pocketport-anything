import csv
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from pocketport.performance import diagnose,compare

ROOT=Path(__file__).resolve().parents[1]
class PerformanceTests(unittest.TestCase):
    def fixture(self,p,scale=1,phase="combat"):
        with p.open("w",newline="") as stream:
            w=csv.writer(stream)
            w.writerow(["phase","frame_ms","cpu_ms","gpu_ms","heap_free_kb","audio_underruns"])
            for i in range(40):
                w.writerow([phase,(30+i)*scale,(25+i)*scale,3,256,0 if i<39 else 1])
    def test_triage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.csv"; self.fixture(p)
            x=diagnose(p,30,{"heap_free_kb":512})["phases"]["combat"]
            self.assertEqual(x["findings"][0]["metric"],"cpu_ms")
            self.assertIn("stream_ms",x["missing_metrics"])
            self.assertEqual(x["findings"][1]["kind"],"below-declared-reserve")
            self.assertEqual(x["findings"][2]["metric"],"audio_underruns")
    def test_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.csv",Path(d)/"b.csv"
            self.fixture(a); self.fixture(b,.5)
            x=compare(a,b)
            self.assertLess(x["phases"]["combat"]["p95_delta_ms"],0)
            self.assertFalse(x["gameplay_equivalence_verified"])
            self.fixture(b,.5,"menu")
            with self.assertRaises(ValueError): compare(a,b)
    def test_bad_telemetry(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.csv"
            for s in ("frame_ms\nnan\n","frame_ms\n0\n","frame_ms,cpu_ms\n30\n"):
                p.write_text(s)
                with self.assertRaises(ValueError): diagnose(p)
    def test_native_helpers(self):
        cc=shutil.which("cc")
        if not cc: self.skipTest("C compiler unavailable")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.c"; exe=Path(d)/"test"; core=ROOT/"runtime/core"
            p.write_text("""
#include "pp_perf.h"
#include <assert.h>
int main(void) {
 PPDrawRange d[]={{1,0,3,1},{1,3,3,1},{1,6,3,0},{1,9,3,1},{2,12,3,1}};
 PPDrawRange out[5]; size_t n=0;
 assert(pp_merge_draw_ranges(d,5,out,5,&n)==0 && n==4 && out[0].count==6);
 assert(out[1].first==6 && out[2].first==9);
 assert(pp_merge_draw_ranges(d,5,out,4,&n)==-1 && n==0);
 PPStreamJob j[]={{1,30,0,0},{2,40,9,1},{3,20,1,0},{4,10,0,1}};
 uint32_t ids[4];
 assert(pp_plan_stream(j,4,75,ids,4,&n)==0 && n==3);
 assert(ids[0]==4 && ids[1]==2 && ids[2]==3);
 assert(pp_plan_stream(j,4,49,ids,4,&n)==1 && n==0);
 j[0].id=2;
 assert(pp_plan_stream(j,4,100,ids,4,&n)==-1 && n==0);
 return 0;
}
""")
            subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror","-I",str(core),str(p),str(core/"pp_perf.c"),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)
