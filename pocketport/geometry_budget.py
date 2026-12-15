"""Exact PPMG vertex deduplication and explicit tiled texture payload budgets."""
from pathlib import Path
import json
import struct
from .field_lab import _regular_file, _no_duplicate_json_keys
from .skyrim.nif import Mesh, decode_mesh, encode_mesh

def compact_mesh(source, dest):
    p=_regular_file(Path(source),1024*1024)
    raw=p.read_bytes()
    m=decode_mesh(raw)
    keys={}
    vertices=[]
    triangles=[]
    for t in m.triangles:
        out=[]
        for i in t:
            v=m.vertices[i]
            key=struct.pack("<8f",*v)
            if key not in keys:
                keys[key]=len(vertices)
                vertices.append(v)
            out.append(keys[key])
        triangles.append(tuple(out))
    if len(vertices)<3:
        raise ValueError("Compaction would violate minimum PPMG vertex count")
    result=encode_mesh(Mesh(tuple(vertices),tuple(triangles),0,0))
    with Path(dest).open("xb") as stream:
        stream.write(result)
    return {"status":"exact-static-mesh-compaction","vertices_before":len(m.vertices),
            "vertices_after":len(vertices),"triangles":len(triangles),
            "bytes_before":len(raw),"bytes_after":len(result),
            "bytes_saved":len(raw)-len(result),
            "scope":"Identical float32 position, normal and UV tuples only. Preserves ordered triangle attributes, not vertex identity or external index references. Static PPMG only; no decimation."}

BITS={"RGBA8":32,"RGB8":24,"RGB565":16,"RGBA5551":16,"RGBA4":16,
      "LA8":16,"L8":8,"A8":8,"LA4":8,"L4":4,"A4":4,"ETC1":4,"ETC1A4":8}

def texture_budget(spec):
    if not isinstance(spec,dict) or set(spec)!={"budget_bytes","textures"}:
        raise ValueError("Expected budget_bytes and textures")
    budget=spec["budget_bytes"]
    textures=spec["textures"]
    if type(budget) is not int or not 0<=budget<=2**40 or not isinstance(textures,list) or len(textures)>10000:
        raise ValueError("Invalid budget or texture count")
    seen=set()
    rows=[]
    for t in textures:
        if not isinstance(t,dict) or set(t)!={"id","width","height","format","levels","required","priority"}:
            raise ValueError("Invalid texture entry")
        id,w,h,fmt,levels,required,priority=(t[k] for k in ("id","width","height","format","levels","required","priority"))
        if not isinstance(id,str) or not id or len(id)>128 or not id.isprintable() or id in seen:
            raise ValueError("Invalid or duplicate texture ID")
        if any(type(v) is not int or v<8 or v>1024 or v&(v-1) for v in (w,h)):
            raise ValueError("Expected power-of-two padded dimensions 8..1024")
        if not isinstance(fmt,str) or fmt not in BITS or type(levels) is not int or not 1<=levels<=min(w,h).bit_length()-3 or type(required) is not bool or type(priority) is not int or not 0<=priority<=2**32-1:
            raise ValueError("Invalid texture format, levels or policy")
        seen.add(id)
        size=sum((w>>i)*(h>>i)*BITS[fmt]//8 for i in range(levels))
        rows.append({"id":id,"payload_bytes":size,"required":required,"priority":priority})
    required_bytes=sum(t["payload_bytes"] for t in rows if t["required"])
    total=sum(t["payload_bytes"] for t in rows)
    selected=[]
    used=0
    if required_bytes<=budget:
        for t in sorted(rows,key=lambda x:(not x["required"],x["priority"])):
            if used+t["payload_bytes"]<=budget:
                selected.append(t["id"])
                used+=t["payload_bytes"]
    selected_ids=set(selected)
    return {"status":"required-payload-exceeds-budget" if required_bytes>budget else "payload-plan",
            "budget_bytes":budget,"required_bytes":required_bytes,"total_payload_bytes":total,
            "selected_payload_bytes":used,"selected":selected,"deferred":[t["id"] for t in rows if t["id"] not in selected_ids],
            "textures":rows,"scope":"Estimated tiled payload only; excludes allocation overhead, fragmentation, render targets and driver memory. Caller must measure actual residency. No conversion performed."}

def budget_file(path):
    p=_regular_file(Path(path),1024*1024)
    return texture_budget(json.loads(p.read_text(encoding="utf-8"),object_pairs_hook=_no_duplicate_json_keys))
