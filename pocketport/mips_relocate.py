"""Explicit MIPS32 overlay relocation, no guessing executable records."""
from __future__ import annotations
import hashlib
import json
import struct
from pathlib import Path

MAX_OVERLAY=16*1024*1024
MAX_RELOCS=65536


def relocate(raw: bytes,base: int,endian: str,records: list[dict]) -> bytes:
    if endian not in ("little","big") or type(base) is not int or base<0 or base%4 or not raw or len(raw)%4 or len(raw)>MAX_OVERLAY or base+len(raw)>0xfffffffc:
        raise ValueError("Invalid MIPS32 overlay mapping")
    if not isinstance(records,list) or len(records)>MAX_RELOCS:
        raise ValueError("Invalid bounded relocation list")
    order="<I" if endian=="little" else ">I"
    result=bytearray(raw); touched=set()
    def get(off):
        if type(off) is not int or off<0 or off%4 or off+4>len(result) or off in touched:
            raise ValueError("Invalid or overlapping relocation offset")
        touched.add(off)
        return struct.unpack_from(order,result,off)[0]
    def put(off,word):
        struct.pack_into(order,result,off,word)
    for item in records:
        if not isinstance(item,dict):
            raise ValueError("Expected relocation object")
        kind=item.get("kind")
        if set(item)!={"kind","offset","value"}|({"lo_offset"} if kind=="HI16_LO16" else set()):
            raise ValueError("Unexpected relocation fields")
        off,v=item["offset"],item["value"]
        if type(v) is not int or not 0<=v<=0xffffffff:
            raise ValueError("Invalid resolved symbol address")
        w=get(off)
        if kind=="R_MIPS_32":
            put(off,v)
        elif kind=="R_MIPS_26":
            if w>>26 not in (2,3) or v%4 or ((base+off+4)^v)&0xf0000000:
                raise ValueError("MIPS jump leaves its encoded 256 MiB region")
            put(off,(w&0xfc000000)|(v>>2&0x3ffffff))
        elif kind=="HI16_LO16":
            lo=item["lo_offset"]; lower=get(lo)
            if w>>26!=15 or lower>>26 not in (9,13,32,33,35,36,37,40,41,43,49,57) or (w>>16&31)!=(lower>>21&31):
                raise ValueError("Invalid HI16/LO16 register or opcode pair")
            upper=(v+0x8000)>>16 if lower>>26!=13 else v>>16
            put(off,(w&0xffff0000)|(upper&65535))
            put(lo,(lower&0xffff0000)|(v&65535))
        else:
            raise ValueError("Unsupported MIPS relocation kind")
    return bytes(result)


def relocate_file(source,manifest,out):
    p,m=Path(source),Path(manifest)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX_OVERLAY:
        raise ValueError("Invalid overlay file")
    if m.is_symlink() or not m.is_file() or m.stat().st_size>4*1024*1024:
        raise ValueError("Invalid overlay manifest")
    data=json.loads(m.read_text())
    if not isinstance(data,dict) or set(data)!={"base","endian","relocations"}:
        raise ValueError("Invalid overlay manifest schema")
    raw=p.read_bytes()
    result=relocate(raw,data["base"],data["endian"],data["relocations"])
    with Path(out).open("xb") as f:f.write(result)
    return {"status":"overlay-relocated","base":data["base"],"endian":data["endian"],
            "relocations":len(data["relocations"]),"sha256":hashlib.sha256(result).hexdigest(),
            "input_sha256":hashlib.sha256(raw).hexdigest()}
