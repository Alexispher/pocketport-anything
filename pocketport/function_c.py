"""Lower typed integer operations to direct, resumable C99 code."""
from pathlib import Path
from .function_ir import ABIS, FloatReg, Function, Insn, MASK, Mem, Reg


def const(x):
    return f"UINT64_C({x & MASK})"


def trunc(value, bits):
    return f"((uint64_t)(uint{bits}_t)({value}))" if bits < 64 else f"((uint64_t)({value}))"


def shift(kind, value, count, bits):
    if kind in ("asr", "ror"):
        return f"pp_{kind}({value},{count},{bits})"
    sym = {"lsl": "<<", "lsr": ">>"}[kind]
    return f"(({value}) {sym} ({count}))"


def reg(index):
    return f"s->r[{index}]" if index != 32 else "UINT64_C(0)"


def address(mem, pc_next):
    parts = [const(mem.displacement)]
    if mem.rip:
        parts.append(const(pc_next))
    if mem.base is not None:
        parts.append(reg(mem.base))
    if mem.index is not None:
        value = reg(mem.index)
        if mem.extend == "s32":
            value = f"pp_sx64({value},32)"
        elif mem.extend == "u32":
            value = trunc(value, 32)
        parts.append(f"{value} * {mem.scale}u")
    return " + ".join(parts)


# C means carry/no-borrow on A64 and carry/borrow on x86.
CONDITIONS = {
    "eq": (4, "Z"), "ne": (4, "!Z"), "cs": (2, "C"), "cc": (2, "!C"),
    "mi": (8, "N"), "pl": (8, "!N"), "vs": (1, "V"), "vc": (1, "!V"),
    "hi": (6, "C && !Z"), "ls": (6, "!C || Z"),
    "a": (6, "!C && !Z"), "be": (6, "C || Z"),
    "ge": (9, "N == V"), "lt": (9, "N != V"),
    "gt": (13, "!Z && N == V"), "le": (13, "Z || N != V"),
    "pe": (16, "P"), "po": (16, "!P"), "al": (0, "1"),
}


def lower(i: Insn, arm: bool):
    op, n, pc = i.op, i.bits, const(i.next)
    width = i.width or n
    size = width // 8
    lines = []
    add = lines.append
    mem = next((v for v in (i.dst, i.a, i.b) if isinstance(v, Mem)), None)
    if mem is not None:
        add(f"uint64_t addr={address(mem, i.next)};")
        if op != "lea":
            if arm and mem.base == 31:
                add("if (s->r[31] & 15u) return PP64_MEMORY;")
            span = size * (2 if op in ("ldp", "stp") else 1)
            add(f"if (!pp_range(addr,base,len,{span})) return PP64_MEMORY;")
            add("uint8_t *ptr=ram+(size_t)(addr-base);")

    def value(x, bits=n):
        if isinstance(x, int):
            return const(x & ((1 << bits) - 1))
        if isinstance(x, FloatReg):
            return trunc(f"s->fp[{x.index}]", bits)
        if isinstance(x, Mem):
            return f"pp_load64(ptr,{size})"
        v = trunc(f"({reg(x.index)} >> {x.lane})" if x.lane else reg(x.index), bits)
        if x.extend:
            ext_width = min(int(x.extend[1:]), bits)
            v = (f"pp_sx64({v},{ext_width})" if x.extend.startswith("s")
                 else trunc(v, ext_width))
            v = trunc(v, bits)
        if x.shift and x.amount:
            v = trunc(shift(x.shift, v, x.amount, bits), bits)
        if x.invert:
            v = trunc(f"~({v})", bits)
        return v

    def put(dst, v):
        if isinstance(dst, FloatReg):
            clear = arm or (op == "fmov" and not isinstance(i.a, FloatReg))
            v = trunc(v, n)
            if clear:
                add(f"s->high[{dst.index}]=0;")
            elif n == 32:
                v = f"(s->fp[{dst.index}] & UINT64_C(0xffffffff00000000)) | {v}"
            add(f"s->fp[{dst.index}]={v};")
        elif isinstance(dst, Reg):
            if not arm and n < 32:
                mask = ((1 << n) - 1) << dst.lane
                add(f"{reg(dst.index)}=({reg(dst.index)} & ~{const(mask)}) | ({trunc(v,n)} << {dst.lane});")
            else:
                add(f"{reg(dst.index)}={trunc(v,n)};")
        elif isinstance(dst, Mem):
            add(f"pp_store64(ptr,{size},{v});")
        else:
            add(f"(void)({v});")

    if i.condition:
        required, expr = CONDITIONS[i.condition]
        if required:
            add(f"if ((s->valid & {required}u)!={required}u) return PP64_FLAGS;")
        check = "".join(f"!!(s->flags & PP64_{c})" if c in "NZCVP" else c for c in expr)
        add(f"int take=({check});")

    def stack_pointer(address_expr):
        add(f"uint64_t sp={address_expr};")
        add("if (!pp_range(sp,base,len,8)) return PP64_MEMORY;")
        return "ram+(size_t)(sp-base)"

    if op == "service":
        add("if (!service) return PP64_SERVICE;")
        add(f"int status=service(context,s,ram,len,base,{int(arm)});")
        add("if (status==2) { s->pc=UINT64_MAX; return PP64_OK; }")
        add("if (status!=1) return PP64_SERVICE;")
        add(f"s->pc={pc};")
        return lines
    if op in ("call", "return", "jump"):
        if op == "return" and not arm:
            at = stack_pointer(reg(4))
            add(f"uint64_t target=pp_load64({at},8);")
        else:
            add(f"uint64_t target={value(i.a,64)};")
        except_return = "target!=UINT64_MAX && " if op == "return" else ""
        add(f"if ({except_return}!pp_target(target)) return PP64_PC;")
        if op == "call":
            if arm:
                add(f"s->r[30]={pc};")
            else:
                at = stack_pointer("s->r[4]-8u")
                add(f"pp_store64({at},8,{pc});")
                add("s->r[4]=sp;")
        elif op == "return" and not arm:
            add(f"s->r[4]=sp+{8+i.b}u;")
        add("s->pc=target;")
        if op == "return":
            add("if (target==UINT64_MAX) return PP64_OK;")
        return lines
    if op in ("branch", "cbz", "cbnz", "tbz", "tbnz"):
        if op != "branch":
            test = value(i.b)
            if op.startswith("t"):
                test = f"({test} & {const(1 << i.aux)})"
            add(f"int take=({test} {'!=' if 'n' in op else '=='} 0);")
        add(f"s->pc=take ? {const(i.a)} : {pc};")
        return lines
    if op == "fmov":
        put(i.dst, value(i.a))
    elif op in ("fadd", "fsub", "fmul", "fdiv", "fcmp"):
        fp = "float" if n == 32 else "double"
        add(f"uint{n}_t ax={value(i.a)}, bx={value(i.b)};")
        add(f"{fp} x,y; memcpy(&x,&ax,sizeof x); memcpy(&y,&bx,sizeof y);")
        add("if (!isfinite(x) || !isfinite(y)) return PP64_FP;")
        if op == "fcmp":
            add("s->flags=x<y ? 8u : (x==y ? 6u : 2u); s->valid=15;" if arm else
                "s->flags=x<y ? PP64_C : (x==y ? PP64_Z : 0u); s->valid=63;")
        else:
            if op == "fdiv":
                add("if (y==0) return PP64_FP;")
            sym = {"fadd":"+", "fsub":"-", "fmul":"*", "fdiv":"/"}[op]
            add(f"{fp} z=x{sym}y; if (!isfinite(z)) return PP64_FP;")
            add("memcpy(&ax,&z,sizeof z);")
            put(i.dst, "ax")
    elif op == "push":
        at = stack_pointer("s->r[4]-8u")
        add(f"pp_store64({at},8,{value(i.a)});")
        add("s->r[4]=sp;")
    elif op in ("pop", "leave"):
        at = stack_pointer(reg(5 if op == "leave" else 4))
        add("s->r[4]=sp+8u;")
        put(Reg(5) if op == "leave" else i.dst, f"pp_load64({at},8)")
    elif op == "ldp":
        put(i.dst, f"pp_load64(ptr,{size})")
        put(i.aux, f"pp_load64(ptr+{size},{size})")
    elif op == "stp":
        add(f"pp_store64(ptr,{size},{value(i.a)});")
        add(f"pp_store64(ptr+{size},{size},{value(i.b)});")
    elif op in ("mov", "zx", "not", "sx", "lea"):
        v = "addr" if op == "lea" else value(i.a, width)
        if op == "sx":
            v = f"pp_sx64({v},{width})"
        if op == "not":
            v = f"~({v})"
        put(i.dst, v)
    elif op == "insert":
        put(i.dst, f"({value(i.a)} & ~{const(i.aux)}) | {const(i.b)}")
    elif op == "setcc":
        put(i.dst, "(unsigned)take")
    elif op.startswith("sel"):
        other = {"sel": "y", "selinc": "y+1", "selneg": "0-y", "selinv": "~y"}[op]
        add(f"uint64_t x={value(i.a)}, y={value(i.b)};")
        if not arm:
            add("if (take) {")
            put(i.dst, "x")
            add("}")
            add("(void)y;")
        else:
            put(i.dst, f"take ? x : ({other})")
    elif op in ("sbfm", "ubfm"):
        r, high = i.b, i.aux
        count = high-r+1 if high >= r else high+1
        v = f"({value(i.a)} >> {r if high >= r else 0})"
        v = f"pp_sx64({v},{count})" if op == "sbfm" else f"({v} & pp_mask({count}))"
        put(i.dst, f"({v}) << {n-r if high < r else 0}")
    elif op != "nop":
        add(f"uint64_t x={value(i.a)}, y={value(i.b)};")
        if op in ("lsl", "lsr", "asr", "ror"):
            add(f"unsigned k=(unsigned)y & {n-1}u;")
            expression = shift(op, "x", "k", n)
        elif op in ("udiv", "sdiv"):
            expression = f"pp_div64(x,y,{n},{int(op=='sdiv')})"
        elif op in ("adc", "sbc", "sbb"):
            add("if (!(s->valid & PP64_C)) return PP64_FLAGS;")
            add(f"unsigned carry=!!(s->flags & PP64_C) {'^ 1u' if op=='sbc' else ''};")
            expression = f"x {'+' if op=='adc' else '-'} y {'+' if op=='adc' else '-'} carry"
        elif op in ("madd", "msub"):
            expression = f"{value(i.aux)} {'+' if op == 'madd' else '-'} x*y"
        else:
            operator = {"add":"+", "inc":"+", "sub":"-", "dec":"-", "cmp":"-",
                        "imul":"*", "and":"&", "or":"|", "xor":"^", "test":"&"}[op]
            expression = f"x {operator} y"
        add(f"uint64_t v={trunc(expression,n)};")
        if i.flags:
            if op in ("add", "sub", "inc", "dec", "cmp"):
                sub = int(op in ("sub", "dec", "cmp"))
                keep = int(op in ("inc", "dec"))
                add(f"pp_arithmetic(s,x,y,v,{n},{sub},{int(not arm)},{keep});")
            elif op in ("adc", "sbc", "sbb"):
                add(f"pp_carry_arithmetic(s,x,y,v,{n},{int(op!='adc')},{int(not arm)},carry);")
            elif op == "imul":
                add(f"pp_imul_flags(s,x,y,{n});")
            elif op in ("lsl", "lsr", "asr"):
                add(f"pp_shift_flags(s,x,v,k,{n},{int(op=='lsl')},{int(op=='asr')});")
            else:
                add(f"s->flags=pp_nzp(v,{n},{int(not arm)}); s->valid={15 if arm else 31};")
        put(i.dst, "v")
    if mem and mem.writeback is not None:
        add(f"{reg(mem.base)}+={const(mem.writeback)};")
    add(f"s->pc={pc};")
    return lines


def emit(fn: Function) -> str:
    arm = fn.isa == "arm64"
    args = ABIS[fn.abi]
    shadow = 32 if fn.abi == "win64" else 0
    sp = 31 if arm else 4
    ret = 0 if arm else 8
    src = [Path(__file__).with_name("guest64.h").read_text(encoding="utf-8")]
    src.append(f"""
int pp64_init(PP64State *s, uint8_t *ram, size_t len, uint64_t base,
              const uint64_t *args, size_t count) {{
    static const unsigned regs[]={{{','.join(map(str,args))}}};
    const size_t nr={len(args)}, spill=count>nr ? count-nr : 0;
    if (!s || !ram || (count && !args) || count>32 || base>UINT64_MAX-len ||
        len < {shadow+ret}u + spill*8u) return PP64_STATE;
    uint64_t top=(base+len-{shadow}u-spill*8u) & ~UINT64_C(15);
    if (top<base || top-base<{ret+16}u) return PP64_STATE;
    memset(s,0,sizeof(*s));
    s->pc={const(fn.entry)};
    s->r[{sp}]=top-{ret}u;
    {"s->r[30]=UINT64_MAX;" if arm else "pp_store64(ram+(size_t)(top-base-8),8,UINT64_MAX);"}
    for (size_t j=0; j<count; ++j) {{
        if (j<nr) s->r[regs[j]]=args[j];
        else pp_store64(ram+(size_t)(top-base)+{shadow}u+(j-nr)*8u,8,args[j]);
    }}
    return PP64_OK;
}}
static inline int pp_target(uint64_t pc) {{
    switch (pc) {{""")
    src.extend(f"    case {const(i.pc)}:" for i in fn.instructions)
    src.append("""        return 1;
    default: return 0;
    }
}
typedef int (*PP64Service)(void *,PP64State *,uint8_t *,size_t,uint64_t,int);
int pp64_run_services(PP64State *s, uint8_t *ram, size_t len, uint64_t base, uint32_t budget,
                      PP64Service service,void *context) {
    (void)service; (void)context;
    if (!s || !ram || base>UINT64_MAX-len) return PP64_STATE;
    if (s->pc==UINT64_MAX) return PP64_OK;
    while (budget--) {
        switch (s->pc) {""")
    for i in fn.instructions:
        src.append(f"        case {const(i.pc)}: {{ /* {i.op} */")
        src.extend("            "+line for line in lower(i, arm))
        src.append("            break;\n        }")
    src.append("""        default: return PP64_PC;
        }
    }
    return PP64_BUDGET;
}
int pp64_run(PP64State *s,uint8_t *ram,size_t len,uint64_t base,uint32_t budget) {
    return pp64_run_services(s,ram,len,base,budget,NULL,NULL);
}
""")
    return "\n".join(src)
