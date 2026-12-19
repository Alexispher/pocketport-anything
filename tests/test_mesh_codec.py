"""Generic PPMG serialization, validation and native C reader."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from pocketport.mesh import Mesh, MeshError, encode_mesh, decode_mesh

def triangle():
    return Mesh(((-10.,-10.,0.,0.,0.,1.,0.,0.),
                 (10.,-10.,0.,0.,0.,1.,1.,0.),
                 (0.,10.,0.,0.,0.,1.,0.,1.)),((0,1,2),))

class MeshCodecTests(unittest.TestCase):
    def test_python_roundtrip(self):
        mesh=triangle()
        rebuilt=decode_mesh(encode_mesh(mesh))
        self.assertEqual(rebuilt,mesh)

    def test_invalid_payload(self):
        raw=encode_mesh(triangle())
        for bad in (raw[:-1],raw+b"x",raw[:-2]+b"\xff\xff"):
            with self.assertRaises(MeshError):
                decode_mesh(bad)

    @unittest.skipUnless(shutil.which("cc") or shutil.which("gcc"),
                         "Host C compiler unavailable")
    def test_native_cpp_free_mesh_loader_and_corruption(self):
        repo = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            mesh=encode_mesh(triangle())
            good, bad = root/"good.ppmg", root/"bad.ppmg"
            good.write_bytes(mesh)
            bad.write_bytes(mesh[:-1])
            program=root/"mesh_test.c"
            program.write_text("""
#include <stdio.h>
#include "pp_mesh.h"
static PPMesh mesh;
int main(int argc, char **argv) {
    if (argc != 2) return 3;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 4;
    int result = pp_mesh_read(f, &mesh);
    fclose(f);
    return result && mesh.vertex_count == 3 &&
           mesh.triangle_count == 1 &&
           mesh.triangles[0].v[2] == 2 ? 0 : 1;
}
""",encoding="utf8")
            executable=root/"mesh_test"
            cc=shutil.which("cc") or shutil.which("gcc")
            build=subprocess.run([cc,"-std=c99","-O2","-Wall","-Wextra",
                                  "-Werror","-I",str(repo/"runtime/core"),
                                  str(program),str(repo/"runtime/core/pp_mesh.c"),
                                  "-lm","-o",str(executable)],capture_output=True,text=True)
            self.assertEqual(build.returncode,0,build.stderr)
            self.assertEqual(subprocess.run([str(executable),str(good)]).returncode,0)
            self.assertNotEqual(subprocess.run([str(executable),str(bad)]).returncode,0)
