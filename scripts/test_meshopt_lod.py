"""Integration check with a real, separately built meshoptimizer helper."""
import sys
import tempfile
from pathlib import Path
from pocketport.skyrim.nif import Mesh, encode_mesh, decode_mesh
from pocketport.mesh_lod import simplify, protected, verify
def main():
    tool=Path(sys.argv[1]).resolve()
    n=12
    verts=tuple((float(x),float(y),0.,0.,0.,1.,x/(n-1),y/(n-1)) for y in range(n) for x in range(n))
    tris=[]
    for y in range(n-1):
        for x in range(n-1):
            i=y*n+x
            tris.extend(((i,i+1,i+n),(i+1,i+n+1,i+n)))
    mesh=Mesh(verts,tuple(tris),0,0)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"grid.ppmg"; q=Path(d)/"lod.ppmg"
        p.write_bytes(encode_mesh(mesh))
        report=simplify(p,q,tool,120,.05,True)
        out=decode_mesh(q.read_bytes())
        b,l=protected(mesh)
        verify(mesh,[i for t in out.triangles for i in t],b,l)
        assert out.vertices==decode_mesh(p.read_bytes()).vertices
        assert 0<len(out.triangles)<len(mesh.triangles),report
        print("Real meshoptimizer grid:",report)
if __name__=="__main__": main()
