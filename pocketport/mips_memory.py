"""Scoped MIPS-I static lifting with an explicit R3000A-style load delay."""
from pathlib import Path
import struct

MAX_WORDS = 4096
PRELUDE = r'''#include <stdint.h>
#include <stddef.h>
/* State and memory must be disjoint. Zero-initialize state; pc is a word index.
 * Result: 0 returned, 1 budget, 2 invalid state/PC, 3 RAM fault.
 * No exception delivery, MMIO, virtual address translation or external calls. */
typedef struct {
    uint32_t r[32], pc, pending_reg, pending_value, delay, next, stopped;
} PPMipsState;
static inline uint32_t read_reg(PPMipsState *s, unsigned r) { return r ? s->r[r] : 0; }
static inline void retire(PPMipsState *s, unsigned dest, uint32_t value,
                          unsigned load, uint32_t loaded) {
    if (s->pending_reg && s->pending_reg != dest && s->pending_reg != load) s->r[s->pending_reg] = s->pending_value;
    if (dest) s->r[dest] = value;
    s->r[0] = 0; s->pending_reg = load; s->pending_value = loaded;
}
static inline int range_ok(uint32_t a, uint32_t base, size_t len, unsigned n) {
    return a >= base && !(a & (n-1)) && (uint64_t)a+n <= UINT64_C(4294967296) &&
           len >= n && (uint64_t)(a-base) <= len-n;
}
static inline uint32_t get_ram(const uint8_t *p, unsigned n, int big) {
    uint32_t v=0;
    for (unsigned i=0;i<n;i++) v |= (uint32_t)p[i] << (8*(big ? n-1-i : i));
    return v;
}
static inline void put_ram(uint8_t *p, unsigned n, int big, uint32_t v) {
    for (unsigned i=0;i<n;i++) p[i]=(uint8_t)(v >> (8*(big ? n-1-i : i)));
}
static inline uint32_t sx(uint32_t v, unsigned bits) {
    uint32_t sign=UINT32_C(1) << (bits-1); return (v ^ sign)-sign;
}
static inline uint32_t sar(uint32_t v, unsigned n) {
    return n ? (v >> n) | ((UINT32_C(0)-(v>>31)) << (32-n)) : v;
}
'''


def lift_memory(raw: bytes, endian: str, *, guest_base: int | None = None) -> str:
    if endian not in ('little', 'big') or not raw or len(raw)%4 or len(raw)>4*MAX_WORDS:
        raise ValueError('Expected 1..4096 aligned MIPS words and explicit endianness')
    words=struct.unpack(('<' if endian=='little' else '>')+'I'*(len(raw)//4),raw)
    n=len(words); big=int(endian=='big'); slots=set(); branches={}
    psx=guest_base is not None
    if psx and (endian!='little' or type(guest_base) is not int or guest_base<0 or guest_base%4 or guest_base+4*n>0x100000000):
        raise ValueError('Invalid PS1 guest code base or byte order')
    jumps={}
    for i,w in enumerate(words):
        op=w>>26; rs=(w>>21)&31; rt=(w>>16)&31; imm=w&65535
        if psx and (op in (2,3) or (op==0 and (w&63) in (8,9))):
            fn=w&63; rd=(w>>11)&31; sh=(w>>6)&31
            if i in slots or i+1>=n or (op==0 and (rt or sh or (fn==8 and rd) or (fn==9 and rd==rs))):
                raise ValueError(f'Invalid jump/delay slot at word {i}')
            slots.add(i+1)
            link=31 if op==3 else rd if op==0 and fn==9 else 0
            addr=guest_base+4*i
            dest=f'UINT32_C({((addr+4)&0xf0000000)|((w&0x3ffffff)<<2)})' if op in (2,3) else f'read_reg(s,{rs})'
            jumps[i]=(dest,link,addr+8)
            continue
        if op in (4,5,6,7) or (op==1 and rt in (0,1)) or w==0x03e00008:
            if i in slots or i+1>=n or (op in (6,7) and rt):
                raise ValueError(f'Invalid branch/delay slot at word {i}')
            slots.add(i+1)
            if w==0x03e00008:
                branches[i]=(n,'1')
            else:
                target=i+1+(imm if imm<32768 else imm-65536)
                if not 0<=target<n or i+2>=n:
                    raise ValueError(f'Branch leaves region at word {i}')
                a=f'read_reg(s,{rs})'; b=f'read_reg(s,{rt})'
                cond={4:f'{a}=={b}',5:f'{a}!={b}',6:f'({a}==0 || ({a}>>31))',7:f'({a}!=0 && !({a}>>31))',1:f'{"!" if rt else ""}({a}>>31)'}[op]
                branches[i]=(target,cond)
    if any(t in slots for t,_ in branches.values()):
        raise ValueError('Branch targets delay slot')
    rows=[PRELUDE,'int pp_mips_memory(PPMipsState *s, uint8_t *ram, size_t len, uint32_t base, uint32_t budget) {',
          '    if (!s || (!ram && len) || s->pending_reg>31 || s->delay>1 || s->stopped>1) return 2;',
          '    (void)base; (void)range_ok; (void)get_ram; (void)put_ram; (void)sx; (void)sar;',
          '    if (s->stopped) return 0;', '    while (budget--) {', '        switch (s->pc) {']
    if psx:
        rows=[PRELUDE, '#include "pp_psx_bus.h"',
              f'static uint32_t dispatch(uint32_t addr) {{ if(addr==UINT32_C(4294967292)) return {n}u; uint32_t off=addr-UINT32_C({guest_base}); return !(off&3) && off/4 < {n}u ? off/4 : {n+1}u; }}',
              'int pp_mips_psx(PPMipsState *s, PPPsxBus *bus, uint32_t budget) {',
              '    if (!s || !bus || s->pending_reg>31 || s->delay>1 || s->stopped>1) return 2;',
              '    (void)range_ok; (void)get_ram; (void)put_ram; (void)sx; (void)sar; (void)dispatch;',
              '    if (s->stopped) return 0;', '    while (budget--) {', '        switch (s->pc) {']
    for i,w in enumerate(words):
        op=w>>26; rs=(w>>21)&31; rt=(w>>16)&31; rd=(w>>11)&31; sh=(w>>6)&31; fn=w&63; imm=w&65535
        si=imm if imm<32768 else imm-65536
        a=f'read_reg(s,{rs})'; b=f'read_reg(s,{rt})'; dest=rt
        rows.append(f'        case {i}: {{')
        rows.append(f'            if (s->delay != {int(i in slots)}u) return 2;')
        if i in jumps:
            target,link,ret=jumps[i]
            rows += [f'            s->next=dispatch({target});',f'            retire(s,{link},UINT32_C({ret & 0xffffffff}),0,0);',
                     f'            s->delay=1; s->pc={i+1}u; break;','        }']
            continue
        if i in branches:
            target,cond=branches[i]
            rows += [f'            s->next = ({cond}) ? {target}u : {i+2}u;',
                     '            retire(s,0,0,0,0);',f'            s->delay=1; s->pc={i+1}u; break;','        }']
            continue
        if op in (32,33,35,36,37,40,41,43):
            width={32:1,33:2,35:4,36:1,37:2,40:1,41:2,43:4}[op]
            rows.append(f'            uint32_t addr={a}+UINT32_C({si & 0xffffffff});')
            if not psx: rows.append(f'            if (!range_ok(addr,base,len,{width})) return 3;')
            if op in (40,41,43):
                rows.append(f'            if (!pp_psx_write(bus,addr,{width},{b})) return 3;' if psx else f'            put_ram(ram+(addr-base),{width},{big},{b});')
                rows.append('            retire(s,0,0,0,0);')
            else:
                if psx:
                    rows.append(f'            uint32_t loaded; if (!pp_psx_read(bus,addr,{width},&loaded)) return 3;')
                expr='loaded' if psx else f'get_ram(ram+(addr-base),{width},{big})'
                if op in (32,33): expr=f'sx({expr},{width*8})'
                rows.append(f'            retire(s,0,0,{rt},{expr});')
        else:
            if op==0 and fn in (0x21,0x23,0x24,0x25,0x26,0x27,0x2a,0x2b) and sh==0:
                dest=rd
                if fn==0x27: expr=f'~({a}|{b})'
                elif fn==0x2a: expr=f'({a}^UINT32_C(2147483648)) < ({b}^UINT32_C(2147483648))'
                else: expr=f'{a} { {0x21:"+",0x23:"-",0x24:"&",0x25:"|",0x26:"^",0x2b:"<"}[fn] } {b}'
            elif op==0 and fn in (0,2,3) and rs==0:
                dest=rd; expr=f'sar({b},{sh})' if fn==3 else f'{b} {"<<" if fn==0 else ">>"} {sh}'
            elif op==0 and fn in (4,6,7) and sh==0:
                dest=rd; expr=f'sar({b},{a}&31)' if fn==7 else f'{b} {"<<" if fn==4 else ">>"} ({a}&31)'
            elif op==9: expr=f'{a}+UINT32_C({si & 0xffffffff})'
            elif op==10: expr=f'({a}^UINT32_C(2147483648)) < UINT32_C({(si & 0xffffffff)^0x80000000})'
            elif op==11: expr=f'{a}<UINT32_C({si & 0xffffffff})'
            elif op in (12,13,14): expr=f'{a} { {12:"&",13:"|",14:"^"}[op] } UINT32_C({imm})'
            elif op==15 and rs==0: expr=f'UINT32_C({imm<<16})'
            else: raise ValueError(f'Unsupported instruction at word {i}: 0x{w:08x}')
            rows.append(f'            retire(s,{dest},{expr},0,0);')
        if i in slots:
            rows += ['            s->delay=0; s->pc=s->next;',f'            if (s->pc=={n}u) {{ s->stopped=1; return 0; }}','            break;']
        else: rows.append(f'            s->pc={i+1}u; break;')
        rows.append('        }')
    rows += ['        default: return 2;', '        }', '    }', '    return 1;', '}', '']
    return '\n'.join(rows)


def lift_memory_file(source: Path, output: Path, endian: str) -> dict:
    source,output=Path(source),Path(output)
    if source.is_symlink() or not source.is_file() or source.stat().st_size>4*MAX_WORDS:
        raise ValueError('Expected a bounded regular raw instruction file')
    with source.open('rb') as f: raw=f.read(4*MAX_WORDS+1)
    generated=lift_memory(raw,endian)
    with output.open('x',encoding='utf-8',newline='\n') as f: f.write(generated)
    return {'status':'c99-generated','words':len(raw)//4,'output':str(output),
            'scope':'Scoped MIPS-I/R3000A-style RAM and load delay; no complete CPU, exceptions, MMIO or game support'}
