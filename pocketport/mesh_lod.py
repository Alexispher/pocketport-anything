"""Optional, explicitly trusted meshoptimizer adapter for visual static PPMG."""
from collections import Counter, defaultdict
from pathlib import Path
import math
import subprocess
import tempfile
from .field_lab import _regular_file
from .skyrim.nif import Mesh, decode_mesh, encode_mesh

def edges(triangles):
    return Counter(tuple(sorted((a,b))) for t in triangles for a,b in zip(t,(t[1],t[2],t[0])))

def protected(mesh):
    e=edges(mesh.triangles)
    if any(len(set(t))!=3 for t in mesh.triangles) or any(n>2 for n in e.values()):
        raise ValueError("Nonmanifold or degenerate input index topology")
    boundary={k for k,n in e.items() if n==1}
    lock={i for k in boundary for i in k}
    positions=defaultdict(list)
    used={i for t in mesh.triangles for i in t}
    for i in used: positions[mesh.vertices[i][:3]].append(i)
    for group in positions.values():
        if len({mesh.vertices[i][3:] for i in group})>1: lock.update(group)
    return boundary,lock

def verify(mesh, indices, boundary, lock):
    if not indices or len(indices)%3 or len(indices)>3*len(mesh.triangles) or any(type(i) is not int or not 0<=i<len(mesh.vertices) for i in indices):
        raise ValueError("Invalid simplified index buffer")
    tris=tuple(tuple(indices[i:i+3]) for i in range(0,len(indices),3))
    if any(len(set(t))!=3 for t in tris): raise ValueError("Degenerate simplified triangle")
    e=edges(tris)
    if any(v>2 for v in e.values()) or not boundary.issubset({k for k,v in e.items() if v==1}) or not lock.issubset(indices):
        raise ValueError("Simplification violates protected border or seam vertices")
    return Mesh(mesh.vertices,tris,0,0)

def simplify(source,dest,tool,target,error,trusted=False):
    if not trusted: raise ValueError("Explicit --execute-trusted-tools required; not a sandbox")
    p=_regular_file(Path(source),1024*1024)
    exe=_regular_file(Path(tool),128*1024*1024).resolve()
    m=decode_mesh(p.read_bytes())
    if type(target) is not int or not 1<=target<=len(m.triangles) or type(error) not in (int,float) or not math.isfinite(error) or not 0<=error<=1:
        raise ValueError("Invalid triangle target or relative error")
    out=Path(dest).absolute()
    if out.exists() or out.is_symlink(): raise FileExistsError(str(out))
    boundary,lock=protected(m)
    rows=[f"{len(m.vertices)} {len(m.triangles)*3} {target*3} {error}"]
    rows+=[" ".join(str(v) for v in vertex)+" "+str(int(i in lock)) for i,vertex in enumerate(m.vertices)]
    rows.append(" ".join(str(i) for t in m.triangles for i in t))
    with tempfile.TemporaryDirectory(prefix="ppa-meshopt-") as tmp:
        output=Path(tmp)/"result"
        with output.open("w+",encoding="utf-8") as stream:
            subprocess.run([str(exe)],input="\n".join(rows)+"\n",text=True,stdout=stream,cwd=tmp,check=True,timeout=60)
        if output.stat().st_size>256*1024: raise ValueError("Excessive optimizer result")
        tokens=output.read_text(encoding="utf-8").split()
    if len(tokens)<2: raise ValueError("Missing optimizer result")
    achieved=float(tokens[0]); count=int(tokens[1])
    if not math.isfinite(achieved) or not 0<=achieved<=error+1e-7 or count!=len(tokens)-2:
        raise ValueError("Invalid optimizer error or index count")
    mesh=verify(m,[int(x) for x in tokens[2:]],boundary,lock)
    with out.open("xb") as stream: stream.write(encode_mesh(mesh))
    return {"status":"visual-lod-candidate","triangles_before":len(m.triangles),"triangles_after":len(mesh.triangles),
            "target_met":len(mesh.triangles)<=target,"relative_error_reported":achieved,"locked_vertices":len(lock),
            "scope":"Third-party simplifier error, not image equivalence. Static visual geometry only; retain original collision, normals/UV attributes and source mesh. Review seams visually."}
