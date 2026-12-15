from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from pocketport.geometry_budget import compact_mesh, texture_budget
from pocketport.skyrim.nif import Mesh, encode_mesh, decode_mesh
from pocketport.frontier import platform_matrix, route

ROOT=Path(__file__).resolve().parents[1]
class GeometryTests(unittest.TestCase):
    def test_exact_compaction(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.ppmg"; q=Path(d)/"out.ppmg"
            a=(0,0,0,0,0,1,0,0); b=(1,0,0,0,0,1,1,0); c=(0,1,0,0,0,1,0,1)
            seam=(0,0,0,0,0,1,1,1)
            original=Mesh((a,b,c,a,seam,b),((0,1,2),(3,5,4)),0,0)
            p.write_bytes(encode_mesh(original))
            result=compact_mesh(p,q); out=decode_mesh(q.read_bytes())
            self.assertEqual(result["vertices_after"],4)
            self.assertEqual(result["bytes_saved"],64)
            def expanded(m): return [tuple(struct.pack("<8f",*m.vertices[i]) for i in t) for t in m.triangles]
            self.assertEqual(expanded(original),expanded(out))
            with self.assertRaises(FileExistsError): compact_mesh(p,q)
    def test_texture_plan(self):
        def tex(id,fmt,required,priority,levels=1):
            return dict(id=id,width=16,height=16,format=fmt,levels=levels,required=required,priority=priority)
        s={"budget_bytes":800,"textures":[tex("optional","RGBA8",False,0),tex("terrain","ETC1",True,9,2),tex("hud","RGBA8",True,1)]}
        self.assertEqual(texture_budget(s)["status"],"required-payload-exceeds-budget")
        s["budget_bytes"]=1300
        out=texture_budget(s)
        self.assertEqual(out["required_bytes"],1184)
        self.assertEqual(out["selected"],["hud","terrain"])
        self.assertEqual(out["deferred"],["optional"])
        s["textures"][0]["levels"]=3
        with self.assertRaises(ValueError): texture_budget(s)
    def test_visibility(self):
        cc=shutil.which("cc")
        if not cc: self.skipTest("C compiler unavailable")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.c"; e=Path(d)/"test"; core=ROOT/"runtime/core"
            p.write_text("""
#include "pp_visibility.h"
#include <assert.h>
#include <math.h>
int main(void) {
 PPPlane p[6]={{1,0,0,1},{-1,0,0,1},{0,1,0,1},{0,-1,0,1},{0,0,1,1},{0,0,-1,1}};
 PPAabb inside={{0,0,0},{.5,.5,.5}}, outside={{2,0,0},{3,1,1}}, touching={{1,0,0},{2,1,1}};
 assert(pp_aabb_visible(&inside,p)==1);
 assert(pp_aabb_visible(&outside,p)==0);
 assert(pp_aabb_visible(&touching,p)==1);
 p[5].a=NAN;
 assert(pp_aabb_visible(&outside,p)==-1);
 return 0;
}
""")
            subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror","-I",str(core),str(p),str(core/"pp_visibility.c"),"-lm","-o",str(e)],check=True)
            subprocess.run([str(e)],check=True)
    def test_snes_route(self):
        self.assertIn("snes",{p["id"] for p in platform_matrix()["platforms"]})
        self.assertEqual(route("snes","new3ds",has_source=True)["native_compatibility"],"unverified")
