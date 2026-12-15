"""Static C99 lifting of bounded MIPS-I register-only blocks, not a full CPU."""
from pathlib import Path
import struct

MAX_WORDS = 4096


def lift(raw: bytes, endian: str = "little") -> str:
    if endian not in ("little", "big") or not raw or len(raw) % 4 or len(raw) > 4 * MAX_WORDS:
        raise ValueError("Expected 1..4096 aligned MIPS words and explicit endianness")
    words = struct.unpack(("<" if endian == "little" else ">") + "I" * (len(raw) // 4), raw)
    n = len(words)
    # An isolated code region: execution starts at word 0; JR $ra returns.
    # No memory, exceptions, external calls, or arbitrary indirect jumps.
    rows = ["#include <stdint.h>", "/* r: 32 guest registers; return 0=returned, 1=budget, 2=bad PC. */",
            "int pp_mips_block(uint32_t r[32], uint32_t *pc, uint32_t budget) {",
            "    if (!r || !pc) return 2;", "    r[0] = 0;",
            "    while (budget) {", "        switch (*pc) {"]

    def reg(i):
        return f"r[{i}]" if i else "UINT32_C(0)"

    def plain(w, i):
        op, rs, rt, rd, sh, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31, w & 63
        imm = w & 65535
        sx = imm if imm < 32768 else imm - 65536
        a, b = reg(rs), reg(rt)
        dest = rt
        if op == 0 and fn in (0x21, 0x23, 0x24, 0x25, 0x26, 0x27, 0x2b) and sh == 0:
            dest = rd
            if fn == 0x27:
                expr = f"~({a} | {b})"
            else:
                symbol = {0x21: '+', 0x23: '-', 0x24: '&', 0x25: '|', 0x26: '^', 0x2b: '<'}[fn]
                expr = f"{a} {symbol} {b}"
        elif op == 0 and fn in (0, 2, 3) and rs == 0:
            dest = rd
            if fn == 3:
                expr = b if sh == 0 else f"({b} >> {sh}) | ((UINT32_C(0) - ({b} >> 31)) << {32-sh})"
            else:
                expr = f"{b} {'<<' if fn == 0 else '>>'} {sh}"
        elif op == 9:
            expr = f"{a} + UINT32_C({sx & 0xffffffff})"
        elif op in (12, 13, 14):
            expr = f"{a} { {12:'&',13:'|',14:'^'}[op] } UINT32_C({imm})"
        elif op == 15 and rs == 0:
            expr = f"UINT32_C({imm << 16})"
        elif op == 11:
            expr = f"{a} < UINT32_C({sx & 0xffffffff})"
        else:
            raise ValueError(f"Unsupported or malformed MIPS instruction at word {i}: 0x{w:08x}")
        return f"r[{dest}] = {expr};" if dest else "(void)0;"

    slots = set()
    branches = {}
    for i, w in enumerate(words):
        op = w >> 26
        if op in (4, 5) or w == 0x03e00008:
            if i in slots or i + 1 >= n:
                raise ValueError("Control transfer in delay slot or missing delay slot")
            slots.add(i + 1)
            if w == 0x03e00008:
                branches[i] = None
            else:
                imm = w & 65535
                target = i + 1 + (imm if imm < 32768 else imm - 65536)
                if not 0 <= target < n or i + 2 >= n:
                    raise ValueError("Branch leaves isolated region")
                branches[i] = target
    if any(t in slots for t in branches.values() if t is not None):
        raise ValueError("Branch targets a delay slot")
    for i, w in enumerate(words):
        if i in slots:
            continue
        rows.append(f"        case {i}: {{")
        if i in branches:
            rows.append("            if (budget < 2) return 1;")
            target = branches[i]
            if target is not None:
                a, b = reg((w >> 21) & 31), reg((w >> 16) & 31)
                rows.append(f"            uint32_t next = ({a} {'==' if w >> 26 == 4 else '!='} {b}) ? {target}u : {i+2}u;")
            rows.append("            " + plain(words[i+1], i+1))
            rows.append("            budget -= 2;")
            if target is None:
                rows.append(f"            *pc = {n}u; return 0;")
            else:
                rows.append("            *pc = next; break;")
        else:
            rows.append("            " + plain(w, i))
            rows.append(f"            --budget; *pc = {i+1}u; break;")
        rows.append("        }")
    rows += ["        default: return 2;", "        }", "    }", "    return 1;", "}", ""]
    return "\n".join(rows)


def lift_file(source: Path, output: Path, endian: str = "little") -> dict:
    source, output = Path(source), Path(output)
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 4 * MAX_WORDS:
        raise ValueError("Expected a bounded regular raw instruction file")
    with source.open("rb") as f:
        raw = f.read(4 * MAX_WORDS + 1)
    generated = lift(raw, endian)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(generated)
    return {"status": "c99-generated", "words": len(raw)//4, "output": str(output),
            "scope": "Register-only MIPS-I subset; no memory, ABI, device or game support"}
