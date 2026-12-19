"""Bounded fixed-address executable loading and reachable-code discovery."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import struct
from . import a64_decode, x64_decode, function_project as fp
from .function_ir import ABIS, Block, Function, MAX_INSNS, Insn
from .image_map import _map
from .function_c import emit

MAX_FILE = 16 * 1024 * 1024
STACK = 65536
HEAP = 65536
CONTROL = {"jump", "return", "call", "branch", "cbz", "cbnz", "tbz", "tbnz"}


@dataclass
class Loaded:
    format: str
    isa: str
    abi: str
    entry: int
    base: int
    ram: bytes
    ram_bytes: int
    segments: list
    sha256: str

    def fetch(self, pc, size):
        for seg in self.segments:
            start = seg["address"]
            end = start + seg["file_bytes"]
            if "x" in seg["permissions"] and start <= pc < end:
                return self.ram[pc-self.base: min(pc+size, end)-self.base]
        raise ValueError(f"Reachable PC {pc:#x} is not file-backed executable code")


def load(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size > MAX_FILE:
        raise ValueError("Expected regular executable up to 16 MiB")
    with p.open("rb") as f:
        raw = f.read(MAX_FILE+1)
        if len(raw) > MAX_FILE:
            raise ValueError("Executable exceeds file budget")
        f.seek(0)
        m = _map(f, len(raw))
    isa = m["architecture"]
    if isa not in ("arm64", "x86-64") or m["format"] not in ("ELF", "PE"):
        raise ValueError("Fixed-address generation supports ARM64/x86-64 ELF and x86-64 PE")
    if m["format"] == "ELF":
        if raw[4:6] != b"\x02\x01" or struct.unpack_from("<H",raw,16)[0] != 2:
            raise ValueError("Expected little-endian fixed-address ELF64 ET_EXEC")
        phoff = struct.unpack_from("<Q",raw,32)[0]
        entsize, count = struct.unpack_from("<HH",raw,54)
        for i in range(count):
            kind, = struct.unpack_from("<I",raw,phoff+i*entsize)
            if kind in (2, 3, 7):  # DYNAMIC, INTERP, TLS
                raise ValueError("Dynamic linking, interpreter and TLS are not supported")
        abi = "aapcs64" if isa == "arm64" else "sysv"
    else:
        if isa != "x86-64":
            raise ValueError("PE64 requires x86-64 Win64 ABI")
        pe, = struct.unpack_from("<I",raw,60)
        size, = struct.unpack_from("<H",raw,pe+20)
        opt=raw[pe+24:pe+24+size]
        if len(opt)<112 or struct.unpack_from("<H",opt)[0]!=0x20b:
            raise ValueError("Expected PE32+")
        count,=struct.unpack_from("<I",opt,108)
        if count > (len(opt)-112)//8:
            raise ValueError("Truncated PE data directory")
        # Imports, TLS, bound/delay imports, CLR and relocation tables require
        # an OS loader. Fixed-address input must be linked without those.
        for idx in (1,5,9,11,12,13,14):
            if idx<count and any(struct.unpack_from("<II",opt,112+idx*8)):
                raise ValueError(f"Unsupported PE loader directory {idx}")
        abi="win64"
    segments=sorted(m["segments"],key=lambda s:s["address"])
    if not segments:
        raise ValueError("No loadable segments")
    base=segments[0]["address"] & ~15
    end=base
    for s in segments:
        if s["address"]<end:
            raise ValueError("Overlapping loaded segments")
        end=s["address"]+s["memory_bytes"]
    image_size=end-base
    ram_bytes=(image_size+STACK+HEAP+15)&~15
    if image_size>fp.MAX_IMAGE or ram_bytes>fp.MAX_RAM:
        raise ValueError("Loaded address span exceeds image/guest RAM budget")
    if end+STACK+HEAP+16 >= 2**64:
        raise ValueError("Guest stack address overflow")
    ram=bytearray(image_size)
    for s in segments:
        off=s["address"]-base
        ram[off:off+s["file_bytes"]]=raw[s["offset"]:s["offset"]+s["file_bytes"]]
    image=Loaded(m["format"],isa,abi,m["entry"],base,bytes(ram),ram_bytes,segments,fp.digest(raw))
    image.fetch(image.entry,4 if isa=="arm64" else 1)
    return image


def discover(image, indirect_targets=(), services=False):
    """Follow actual successors, not the whole .text or padding. Explicit
    indirect seeds must be executable instruction boundaries."""
    arm=image.isa=="arm64"
    seeds=tuple(dict.fromkeys((image.entry,*indirect_targets)))
    if len(seeds)>MAX_INSNS:
        raise ValueError("Too many indirect target seeds")
    pending=list(seeds)
    ops={}
    occupied={}
    edges={}
    while pending:
        pc=pending.pop()
        if pc in ops:
            continue
        if pc in occupied:
            raise ValueError(f"Target {pc:#x} inside decoded instruction")
        if len(ops)>=MAX_INSNS:
            raise ValueError("Reachable instruction budget exceeded")
        try:
            if arm:
                data=image.fetch(pc,4)
                if pc%4 or len(data)!=4:
                    raise ValueError("Misaligned or incomplete ARM64 instruction")
                word=int.from_bytes(data,"little")
                ins=(Insn(pc,4,"service") if services and word==0xd400a081 else a64_decode.decode_one(word,pc))
            else:
                data=image.fetch(pc,15)
                ins=(Insn(pc,2,"service") if services and data[:2]==b"\x0f\x05" else x64_decode.Reader(data,pc).one())
        except ValueError as exc:
            raise ValueError(f"{image.isa} executable PC {pc:#x}: {exc}") from exc
        for pos in range(pc,ins.next):
            if pos in occupied:
                raise ValueError(f"Overlapping instructions at {pos:#x}")
            occupied[pos]=pc
        ops[pc]=ins
        successors=[]
        if ins.op in CONTROL and isinstance(ins.a,int):
            successors.append(ins.a)
        if ins.op not in ("return","jump"):
            successors.append(ins.next)
        edges[pc]=tuple(dict.fromkeys(successors))
        pending.extend(successors)
    starts=set(seeds)
    for pc,ins in ops.items():
        if ins.op in CONTROL:
            starts.update(edges[pc])
    # Also split before merged fallthroughs (joins and discontiguous regions).
    pred={}
    for values in edges.values():
        for pc in values:
            pred[pc]=pred.get(pc,0)+1
    starts.update(pc for pc,n in pred.items() if n>1)
    blocks=[]
    for start in sorted(starts):
        pc=start
        while True:
            i=ops[pc]
            if i.op in CONTROL or i.next in starts or i.next not in ops:
                blocks.append(Block(start,i.next,edges[pc],
                    i.op in CONTROL and not isinstance(i.a,int)))
                break
            pc=i.next
    return Function(image.isa,image.abi,image.entry,tuple(ops[pc] for pc in sorted(ops)),tuple(blocks))


def create(source,out,*,indirect_targets=(),args=(),expected=None,steps=100000,services=False,asset=None):
    image=load(source)
    fn=discover(image,indirect_targets,services)
    if asset and not services:
        raise ValueError("An asset requires the explicit PPA service ABI")
    resource=b""
    if asset:
        p=Path(asset)
        if p.is_symlink() or not p.is_file() or p.stat().st_size>fp.MAX_IMAGE:
            raise ValueError("Expected regular read-only asset up to 1 MiB")
        resource=p.read_bytes()
    graph=fn.report()
    graph["loader"]={"format":image.format,"sha256":image.sha256,
                     "segments":image.segments,"ram_base":image.base}
    return fp.create(source,out,isa=image.isa,abi=image.abi,
        ram_base=image.base,ram_bytes=image.ram_bytes,args=args,expected=expected,steps=steps,
        _translation=(emit(fn),graph,image.sha256),_data=image.ram,
        _services=services,_asset=resource)
