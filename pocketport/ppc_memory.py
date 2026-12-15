"""PPC D-form scalar memory operations to bounded C99, big endian.

Guest RAM is caller-owned. All memory accesses are aligned, range checked,
and do not perform MMIO. Effective addresses wrap to the guest register width.
Earlier completed instructions remain committed if a later instruction faults.
"""
from pathlib import Path
import struct
from .ppc_block import decode as decode_alu

OPS={32:("load",4,False),34:("load",1,False),40:("load",2,False),
     42:("load",2,True),36:("store",4,False),38:("store",1,False),
     44:("store",2,False)}

def decode(data,bits):
    if bits not in (32,64) or not 0<len(data)<=16384 or len(data)%4:
        raise ValueError("Expected bounded PPC32/PPC64 big-endian words")
    out=[]
    for i,(w,) in enumerate(struct.iter_unpack(">I",data)):
        op=w>>26
        if op in OPS:
            action,width,signed=OPS[op]
            d=(w>>21)&31; a=(w>>16)&31; imm=w&65535
            off=imm if imm<32768 else imm-65536
            out.append(("mem",action,width,signed,d,a,off))
        else:
            try: out.append(("alu",*decode_alu(struct.pack(">I",w),bits)[0]))
            except ValueError as e: raise ValueError(f"Unsupported PPC instruction at {i*4:#x}: {w:08x}") from e
    return out

def emit_c(data,bits=32):
    ops=decode(data,bits)
    t=f"uint{bits}_t"; macro=f"UINT{bits}_C"; mask=(1<<bits)-1
    lines=["#include <stdint.h>","#include <stddef.h>",
           f"int pp_ppc{bits}_memory({t} r[32], uint8_t *ram, size_t size, {t} base) {{",
           "    if (!r || !ram) return -1;", "    (void)size; (void)base;"]
    for item in ops:
        if item[0]=="alu":
            _,op,d,a,b=item
            if op=="addi": expr=(f"r[{a}]" if a else f"{macro}(0)")+f" + {macro}({b})"
            elif op in ("or","xor"): expr=f"r[{a}] "+("|" if op=="or" else "^")+f" {macro}({b})"
            elif op=="subf": expr=f"r[{b}]-r[{a}]"
            else: expr=f"r[{a}] "+{"add":"+","and_reg":"&","xor_reg":"^","or_reg":"|"}[op]+f" r[{b}]"
            lines.append(f"    r[{d}] = {expr};")
            continue
        _,action,width,signed,d,a,off=item
        ra=f"r[{a}]" if a else f"{macro}(0)"
        lines += ["    {",f"        {t} ea={ra}+{macro}({off&mask});",
                  f"        if (ea < base || (ea & {width-1}u)) return -2;",
                  "        uint64_t delta=(uint64_t)(ea-base);",
                  f"        if (delta>size || {width}u>size-(size_t)delta) return -3;",
                  "        size_t pos=(size_t)delta;"]
        if action=="load":
            lines += ["        uint32_t v=0;",f"        for (unsigned i=0;i<{width}u;++i) v=(v<<8)|ram[pos+i];"]
            if signed:
                lines.append(f"        r[{d}]=({t})v | ((v&0x8000u)?{macro}(0x{mask^65535:x}):0);")
            else: lines.append(f"        r[{d}]=({t})v;")
        else:
            lines.append(f"        for (unsigned i=0;i<{width}u;++i) ram[pos+i]=(uint8_t)(r[{d}]>>(8u*({width-1}u-i)));")
        lines.append("    }")
    return "\n".join(lines+["    return 0;","}",""])

def lift_file(source,dest,bits=32):
    p=Path(source)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>16384: raise ValueError("Expected bounded regular block")
    data=p.read_bytes()
    code=emit_c(data,bits)
    with Path(dest).open("x",encoding="utf-8") as f: f.write(code)
    return {"status":f"translated-scoped-ppc{bits}-memory-block","instructions":len(data)//4,
            "scope":"Bounded scalar RAM and integer ALU; no MMIO, control flow, ABI or game execution"}
