"""Original bounded straight-line PPC32 integer block decoder and C99 generator.

Not a Gekko/Xenon/Cell CPU implementation. No control flow, vector, floating
point, flags, exceptions, or memory. Unsupported encodings fail before output.
"""
from pathlib import Path
import struct

MASK = 0xffffffff
MAX_WORDS = 4096

def decode(data, bits=32):
    if bits not in (32,64): raise ValueError("Expected PPC32 or PPC64")
    mask=(1<<bits)-1
    if not data or len(data)%4 or len(data)>4*MAX_WORDS:
        raise ValueError("Expected 1..4096 big-endian instruction words")
    result=[]
    for offset,(w,) in enumerate(struct.iter_unpack(">I",data)):
        op, a, b, c = w>>26, (w>>21)&31, (w>>16)&31, (w>>11)&31
        imm=w&65535
        signed=imm if imm<32768 else imm-65536
        if op in (14,15):
            result.append(("addi",a,b, (signed << (16 if op==15 else 0)) & mask))
        elif op in (24,25,26,27):
            result.append(("or" if op in (24,25) else "xor",b,a,
                           imm << (16 if op in (25,27) else 0)))
        elif op==31 and not w&1:
            xo=(w>>1)&1023
            if xo in (266,40):
                result.append(("add" if xo==266 else "subf",a,b,c))
            elif xo in (28,316,444):
                result.append(({28:"and_reg",316:"xor_reg",444:"or_reg"}[xo],b,a,c))
            else:
                raise ValueError(f"Unsupported PPC word at {offset*4:#x}: {w:08x}")
        else:
            raise ValueError(f"Unsupported PPC word at {offset*4:#x}: {w:08x}")
    return result

def interpret(data, registers, bits=32):
    ops=decode(data,bits)
    mask=(1<<bits)-1
    if len(registers)!=32 or any(type(v) is not int or not 0<=v<=mask for v in registers):
        raise ValueError("Expected 32 unsigned registers within selected width")
    r=list(registers)
    for op,d,a,b in ops:
        if op=="addi": v=(r[a] if a else 0)+b
        elif op=="or": v=r[a]|b
        elif op=="xor": v=r[a]^b
        elif op=="add": v=r[a]+r[b]
        elif op=="subf": v=r[b]-r[a]
        elif op=="and_reg": v=r[a]&r[b]
        elif op=="xor_reg": v=r[a]^r[b]
        else: v=r[a]|r[b]
        r[d]=v&mask
    return r

def emit_c(data, bits=32):
    if bits not in (32,64): raise ValueError("Expected PPC32 or PPC64")
    name="pp_ppc_block" if bits==32 else "pp_ppc64_block"
    macro=f"UINT{bits}_C"
    out=["#include <stdint.h>",f"void {name}(uint{bits}_t r[32]) {{"]
    for op,d,a,b in decode(data,bits):
        if op=="addi": expr=(f"r[{a}]" if a else f"{macro}(0)") + f" + {macro}({b})"
        elif op in ("or","xor"): expr=f"r[{a}] "+ ("|" if op=="or" else "^")+f" {macro}({b})"
        elif op=="subf": expr=f"r[{b}] - r[{a}]"
        else: expr=f"r[{a}] "+{"add":"+","and_reg":"&","xor_reg":"^","or_reg":"|"}[op]+f" r[{b}]"
        out.append(f"    r[{d}] = {expr};")
    return "\n".join(out+["}",""])

def lift_file(source,destination,bits=32):
    p=Path(source)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX_WORDS*4:
        raise ValueError("Expected bounded regular local block file")
    data=p.read_bytes()
    code=emit_c(data,bits)
    with Path(destination).open("x",encoding="utf-8") as f: f.write(code)
    return {"status":f"translated-scoped-ppc{bits}-block","instructions":len(data)//4,
            "scope":"Straight-line GPR integer semantics only; no guest ABI, GPU or game compatibility"}
