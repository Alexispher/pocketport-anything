"""Original SM83 register ALU and Thumb-1 immediate ALU C99 emitters.

No instruction fetch from guest memory, branching, interrupts or timing.
SM83 register order B,C,D,E,H,L,(unused),A,F. Thumb uses R0..R15 and
an NZCV word in slot 16 (bits 31..28). No IT state.
"""
from pathlib import Path
import struct

ISAS=("sm83","thumb")
LIMIT=16384

def _sm83(data):
    i=0
    while i<len(data):
        op=data[i]; start=i; i+=1
        if op==0: continue
        if op&0xc7==0x06 and (op>>3)&7!=6:
            if i==len(data): raise ValueError("Truncated SM83 immediate")
            yield ("mov", (op>>3)&7, data[i], True); i+=1
        elif 0x40<=op<=0x7f and (op>>3)&7!=6 and op&7!=6:
            yield ("mov",(op>>3)&7,op&7,False)
        elif 0x80<=op<=0xbf and op&7!=6:
            yield (("add","adc","sub","sbc","and","xor","or","cp")[(op>>3)&7],7,op&7,False)
        elif op in (0xc6,0xce,0xd6,0xde,0xe6,0xee,0xf6,0xfe):
            if i==len(data): raise ValueError("Truncated SM83 ALU immediate")
            yield (("add","adc","sub","sbc","and","xor","or","cp")[(op>>3)&7],7,data[i],True); i+=1
        elif op&0xc7 in (4,5) and (op>>3)&7!=6:
            yield ("dec" if op&1 else "inc",(op>>3)&7,1,True)
        else: raise ValueError(f"Unsupported SM83 opcode at {start:#x}: {op:02x}")

def _thumb(data):
    if len(data)%2: raise ValueError("Truncated Thumb word")
    for i,(w,) in enumerate(struct.iter_unpack("<H",data)):
        if w&0xe000==0x2000:
            yield (("mov","cmp","add","sub")[(w>>11)&3],(w>>8)&7,w&255)
        elif w&0xff00==0x4600:
            d=(w&7)|((w>>4)&8); s=(w>>3)&15
            if d>=13 or s>=13 or (d<8 and s<8):
                raise ValueError("Unsupported Thumb high-register MOV")
            yield ("copy",d,s)
        else: raise ValueError(f"Unsupported Thumb word at {2*i:#x}: {w:04x}")

def emit_c(data,isa):
    if isa not in ISAS or not 0<len(data)<=LIMIT: raise ValueError("Invalid ISA or block size")
    if isa=="sm83":
        ops=list(_sm83(data))
        lines=["#include <stdint.h>","void pp_sm83_block(uint8_t r[9]) {","    r[8] &= 0xf0u;"]
        for op,d,b,imm in ops:
            y=f"{b}u" if imm else f"r[{b}]"
            if op=="mov": lines.append(f"    r[{d}] = (uint8_t){y};"); continue
            lines += ["    {",f"        uint32_t a=r[{d}], b={y}, v=0, f=0;"]
            if op in ("add","adc","sub","sbc","cp","inc","dec"):
                sub=op in ("sub","sbc","cp","dec")
                carry="((r[8]>>4)&1u)" if op in ("adc","sbc") else "0u"
                lines.append(f"        uint32_t c={carry};")
                if sub:
                    lines += ["        v=(a-b-c)&255u;","        f=64u | (((a&15u)<((b&15u)+c))?32u:0u);",
                              "        f |= (a<b+c)?16u:0u;"]
                else:
                    lines += ["        v=(a+b+c)&255u;","        f=(((a&15u)+(b&15u)+c)>15u)?32u:0u;",
                              "        f |= (a+b+c>255u)?16u:0u;"]
                if op in ("inc","dec"): lines.append("        f=(f&0xe0u)|(r[8]&16u);")
            else:
                symbol={"and":"&","or":"|","xor":"^"}[op]
                lines.append(f"        v=a {symbol} b; f={'32u' if op=='and' else '0u'};")
            lines.append("        r[8]=(uint8_t)(f|(v==0?128u:0u));")
            if op!="cp": lines.append(f"        r[{d}]=(uint8_t)v;")
            lines.append("    }")
    else:
        ops=list(_thumb(data))
        lines=["#include <stdint.h>","void pp_thumb_block(uint32_t r[17]) {","    (void)r;"]
        for op,d,b in ops:
            if op=="copy": lines.append(f"    r[{d}]=r[{b}];"); continue
            if op=="mov":
                lines += [f"    r[{d}]={b}u;",f"    r[16]=(r[16]&UINT32_C(0x30000000))|({b}u==0?UINT32_C(0x40000000):0u);"]
                continue
            lines += ["    {",f"        uint32_t a=r[{d}], b={b}u, v;","        uint32_t c, ov;"]
            if op=="add":
                lines += ["        v=a+b; c=v<a;","        ov=((~(a^b)&(a^v))>>31);"]
            else:
                lines += ["        v=a-b; c=a>=b;","        ov=(((a^b)&(a^v))>>31);"]
            lines.append("        r[16]=(v&UINT32_C(0x80000000))|((v==0)?UINT32_C(0x40000000):0u)|(c<<29)|(ov<<28);")
            if op!="cmp": lines.append(f"        r[{d}]=v;")
            lines.append("    }")
    return "\n".join(lines+["}",""])

def lift_file(source,dest,isa):
    p=Path(source)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>LIMIT: raise ValueError("Expected bounded local block")
    data=p.read_bytes()
    c=emit_c(data,isa)
    with Path(dest).open("x",encoding="utf-8") as f: f.write(c)
    return {"status":"translated-scoped-retro-block","isa":isa,"input_bytes":len(data),
            "scope":"Register and flag subset only; no guest memory, timing, ABI or game execution"}
