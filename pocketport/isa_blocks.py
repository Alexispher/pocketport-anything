"""Original scoped integer block lifters for A32, A64 and x86/x64.
No control flow, memory, status flags, PC/stack semantics, ABI or operating system.
Instructions with architectural flag side effects are rejected.
"""
from pathlib import Path
import struct

ISAS=("arm32","arm64","x86","x86-64")
LIMIT=16384

def decode(data, isa):
    if isa not in ISAS or not 0<len(data)<=LIMIT:
        raise ValueError("Invalid ISA or block size")
    out=[]
    def add(op,d,a,b,bits,imm=True):
        out.append((op,d,a,b,bits,imm))
    def unsupported(offset):
        raise ValueError(f"Unsupported {isa} instruction at {offset:#x}")
    if isa in ("arm32","arm64"):
        if len(data)%4: raise ValueError("Truncated ARM instruction")
        for i,(w,) in enumerate(struct.iter_unpack("<I",data)):
            if isa=="arm32":
                if w>>28!=14 or w&0x0c100000: unsupported(i*4)
                code=(w>>21)&15; a=(w>>16)&15; d=(w>>12)&15
                op={0:"and",1:"xor",2:"sub",4:"add",12:"or",13:"mov",15:"not"}.get(code)
                if op is None or d==15 or (op in ("mov","not") and a!=0) or a==15:
                    unsupported(i*4)
                if w&(1<<25):
                    v=w&255; rot=((w>>8)&15)*2
                    b=((v>>rot)|(v<<(32-rot)))&0xffffffff
                    add(op,d,a,b,32)
                else:
                    if w&0xff0 or (w&15)==15: unsupported(i*4)
                    add(op,d,a,w&15,32,False)
            else:
                bits=64 if w>>31 else 32
                d=w&31; a=(w>>5)&31
                if w&0x3f800000==0x11000000: # ADD/SUB immediate, no S
                    if d==31 or a==31: unsupported(i*4)
                    v=(w>>10)&4095
                    if w&(1<<22): v<<=12
                    add("sub" if w&(1<<30) else "add",d,a,v,bits)
                elif w&0x7f800000 in (0x52800000,0x72800000): # MOVZ/MOVK
                    shift=((w>>21)&3)*16
                    if d==31 or shift>=bits: unsupported(i*4)
                    v=((w>>5)&65535)<<shift
                    if w&0x7f800000==0x52800000:
                        add("mov",d,0,v,bits)
                    else:
                        add("insert",d,shift,v,bits)
                else: unsupported(i*4)
        return out
    i=0
    while i<len(data):
        start=i; rex=0
        if isa=="x86-64" and 0x40<=data[i]<=0x4f:
            rex=data[i]; i+=1
        if i>=len(data): unsupported(start)
        bits=64 if rex&8 else 32
        ext_r=8 if rex&4 else 0; ext_b=8 if rex&1 else 0
        op=data[i]; i+=1
        if 0xb8<=op<=0xbf:
            n=bits//8
            if i+n>len(data): unsupported(start)
            add("mov",op-0xb8+ext_b,0,int.from_bytes(data[i:i+n],"little"),bits)
            i+=n
        elif op in (0x89,0x8b,0xf7):
            if i>=len(data): unsupported(start)
            mod=data[i]; i+=1
            if mod>>6!=3: unsupported(start)
            reg=((mod>>3)&7)+ext_r; rm=(mod&7)+ext_b
            if op==0xf7:
                if ((mod>>3)&7)!=2 or ext_r: unsupported(start)
                add("not",rm,0,rm,bits,False)
            else:
                d,b=(rm,reg) if op==0x89 else (reg,rm)
                add("mov",d,0,b,bits,False)
        else: unsupported(start)
    return out

def interpret(data, isa, registers):
    if len(registers)!=32 or any(type(v) is not int or not 0<=v<2**64 for v in registers):
        raise ValueError("Expected 32 uint64 register slots")
    r=list(registers)
    for op,d,a,b,bits,imm in decode(data,isa):
        mask=(1<<bits)-1
        x=(r[a]&mask) if op!="insert" else 0
        y=(b if imm else r[b])&mask
        if op=="mov": v=y
        elif op=="not": v=~y
        elif op=="add": v=x+y
        elif op=="sub": v=x-y
        elif op=="and": v=x&y
        elif op=="or": v=x|y
        elif op=="xor": v=x^y
        elif op=="insert": v=(r[d]&~(65535<<a))|y
        else: raise AssertionError(op)
        r[d]=v&mask
    return r

def emit_c(data,isa):
    ops=decode(data,isa)
    lines=["#include <stdint.h>",f"void pp_block_{isa.replace('-','_')}(uint64_t r[32]) {{"]
    for op,d,a,b,bits,imm in ops:
        t=f"uint{bits}_t"
        y=f"UINT64_C({b})" if imm else f"(({t})r[{b}])"
        x=f"(({t})r[{a}])" if op!="insert" else "0"
        if op=="mov": expr=y
        elif op=="not": expr=f"~({y})"
        elif op=="insert": expr=f"(r[{d}] & ~UINT64_C({65535<<a})) | {y}"
        else: expr=x+" "+{"add":"+","sub":"-","and":"&","or":"|","xor":"^"}[op]+" "+y
        lines.append(f"    r[{d}] = ({t})({expr});")
    return "\n".join(lines+["}",""])

def lift_file(source,destination,isa):
    p=Path(source)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>LIMIT:
        raise ValueError("Expected bounded regular local block")
    data=p.read_bytes()
    code=emit_c(data,isa)
    with Path(destination).open("x",encoding="utf-8") as out: out.write(code)
    return {"status":"translated-scoped-register-block","isa":isa,
            "instructions":len(decode(data,isa)),
            "scope":"Only documented GPR operations, no memory, control flow, OS or commercial game execution"}
