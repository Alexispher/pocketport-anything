"""AArch64 integer and addressing forms. X31 is SP only where explicitly allowed."""
import struct

from .function_ir import FloatReg, Insn, MASK, Mem, Reg, signed

COND = "eq ne cs cc mi pl vs vc hi ls ge lt gt le al al".split()
SHIFT = ("lsl", "lsr", "asr", "ror")


def zero(index):
    return Reg(index) if index != 31 else 0


def dest(index):
    return Reg(index) if index != 31 else None


def logical_mask(w, bits):
    n = (w >> 22) & 1
    s, r = (w >> 10) & 63, (w >> 16) & 63
    length = ((n << 6) | (63 ^ s)).bit_length() - 1
    if length < 1 or 1 << length > bits:
        raise ValueError("Reserved logical mask")
    width = 1 << length
    s &= width - 1
    r &= width - 1
    if s == width - 1:
        raise ValueError("Reserved all-ones mask")
    unit = (1 << (s + 1)) - 1
    unit = ((unit >> r) | (unit << (width - r))) & ((1 << width) - 1)
    return sum(unit << i for i in range(0, bits, width))


def instructions(data, base):
    for offset, (word,) in enumerate(struct.iter_unpack("<I", data)):
        try:
            yield decode_one(word, base + 4 * offset)
        except ValueError as exc:
            raise ValueError(f"arm64 {base + 4*offset:#x} ({word:#010x}): {exc}") from exc


def decode_one(w, pc):
    bits = 64 if w >> 31 else 32
    d, n, m, t = w & 31, (w >> 5) & 31, (w >> 16) & 31, (w >> 10) & 31
    rd, rn, rm = dest(d), zero(n), zero(m)
    opcode = (w >> 29) & 3
    sh, amt = (w >> 22) & 3, (w >> 10) & 63

    def op(name, *args, size=bits, **kw):
        return Insn(pc, 4, name, size, *args, **kw)

    def rel(value, width):
        return (pc + signed(value, width) * 4) & MASK

    fp_size = 64 if w & (1 << 22) else 32
    if w & 0xffbffc00 == 0x1e204000:
        return op("fmov", FloatReg(d), FloatReg(n), size=fp_size)
    if w & 0xfffffc00 in (0x1e260000, 0x9e660000):
        return op("fmov", rd, FloatReg(n), size=bits)
    if w & 0xfffffc00 in (0x1e270000, 0x9e670000):
        return op("fmov", FloatReg(d), rn, size=bits)
    if w & 0xffa0cc00 == 0x1e200800:
        return op(("fmul","fdiv","fadd","fsub")[(w >> 12) & 3],
                  FloatReg(d), FloatReg(n), FloatReg(m), size=fp_size)
    if w & 0xffa0fc1f == 0x1e202000:
        return op("fcmp", a=FloatReg(n), b=FloatReg(m), size=fp_size, flags=True)
    if w & 0xbf800000 == 0xbd000000:
        size = 64 if w & (1 << 30) else 32
        mem = Mem(n, ((w >> 10) & 4095) * (size // 8))
        if w & (1 << 22):
            return op("fmov", FloatReg(d), mem, size=size)
        return op("fmov", mem, FloatReg(d), size=size)
    if w == 0xd503201f:
        return op("nop")
    branch = {0xd61f0000: "jump", 0xd63f0000: "call", 0xd65f0000: "return"}
    if w & 0xfffffc1f in branch:
        if n == 31:
            raise ValueError("Reserved branch register")
        return op(branch[w & 0xfffffc1f], a=Reg(n) if n != 31 else Reg(32), size=64)
    if w & 0x7c000000 == 0x14000000:
        return op("call" if bits == 64 else "jump", a=rel(w & 0x3ffffff, 26), size=64)
    if w & 0xff000010 == 0x54000000:
        return op("branch", a=rel((w >> 5) & 0x7ffff, 19), condition=COND[w & 15])
    if w & 0x7e000000 == 0x34000000:
        return op("cbnz" if w & (1 << 24) else "cbz",
                  a=rel((w >> 5) & 0x7ffff, 19), b=zero(d))
    if w & 0x7e000000 == 0x36000000:
        return op("tbnz" if w & (1 << 24) else "tbz",
                  a=rel((w >> 5) & 0x3fff, 14), b=zero(d), aux=((w >> 31) << 5) | ((w >> 19) & 31))
    if w & 0x1f000000 == 0x10000000:
        off = signed((((w >> 5) & 0x7ffff) << 2) | opcode, 21)
        address = ((pc & ~4095) + off * 4096) if bits == 64 else pc + off
        return op("mov", rd, address & MASK, size=64)
    if w & 0x1f800000 == 0x12800000 and opcode != 1:
        shift = ((w >> 21) & 3) * 16
        if shift >= bits:
            raise ValueError("Wide move exceeds register")
        value = ((w >> 5) & 65535) << shift
        if opcode == 3:
            return op("insert", rd, zero(d), value, 65535 << shift)
        return op("mov", rd, value if opcode == 2 else ~value & MASK)
    if w & 0x1f800000 == 0x11000000:
        imm = ((w >> 10) & 4095) << (12 if w & (1 << 22) else 0)
        return op("sub" if opcode & 2 else "add", rd if opcode & 1 else Reg(d),
                  Reg(n), imm, flags=bool(opcode & 1))
    if w & 0x1fe00000 == 0x0b200000:
        option, amount = (w >> 13) & 7, (w >> 10) & 7
        if amount > 4:
            raise ValueError("Invalid extension shift")
        width = (8, 16, 32, 64)[option & 3]
        return op("sub" if opcode & 2 else "add", rd if opcode & 1 else Reg(d),
                  Reg(n), Reg(m if m != 31 else 32, "lsl", amount,
                              extend=("s" if option & 4 else "u")+str(width)),
                  flags=bool(opcode & 1))
    if w & 0x1fe0fc00 == 0x1a000000:
        return op("sbc" if opcode & 2 else "adc", rd, rn, rm, flags=bool(opcode & 1))
    if w & 0x7fe0fc00 in (0x1ac00800, 0x1ac00c00):
        return op("sdiv" if w & 0x400 else "udiv", rd, rn, rm)
    if w & 0x3f000000 == 0x18000000:
        kind = w >> 30
        if kind == 3:
            raise ValueError("Unsupported literal prefetch")
        return op("sx" if kind == 2 else "mov", rd,
                  Mem(None, rel((w >> 5) & 0x7ffff, 19)),
                  width=64 if kind == 1 else 32, size=32 if kind == 0 else 64)
    if w & 0x1f200000 == 0x0b000000:
        if sh == 3 or amt >= bits:
            raise ValueError("Invalid addition shift")
        return op("sub" if opcode & 2 else "add", rd, rn,
                  Reg(m if m != 31 else 32, SHIFT[sh], amt), flags=bool(opcode & 1))
    if w & 0x1f000000 == 0x0a000000:
        if amt >= bits:
            raise ValueError("Invalid logical shift")
        b = Reg(m if m != 31 else 32, SHIFT[sh], amt, bool(w & (1 << 21)))
        return op(("and", "or", "xor", "and")[opcode], rd, rn, b, flags=opcode == 3)
    if w & 0x1f800000 == 0x12000000:
        return op(("and", "or", "xor", "and")[opcode], rd if opcode == 3 else Reg(d),
                  rn, logical_mask(w, bits), flags=opcode == 3)
    if w & 0x1f800000 == 0x13000000 and opcode in (0, 2):
        r = (w >> 16) & 63
        if ((w >> 22) & 1) != (w >> 31) or max(r, amt) >= bits:
            raise ValueError("Invalid bitfield")
        return op("sbfm" if opcode == 0 else "ubfm", rd, rn, r, amt)
    if w & 0x7fe0f000 == 0x1ac02000:
        return op(SHIFT[(w >> 10) & 3], rd, rn, rm)
    if w & 0x7fe00000 == 0x1b000000:
        return op("msub" if w & 0x8000 else "madd", rd, rn, rm, zero(t))
    if w & 0x3fe00800 == 0x1a800000:
        kind = ((w >> 29) & 2) | ((w >> 10) & 1)
        return op(("sel", "selinc", "selinv", "selneg")[kind], rd, rn, rm,
                  condition=COND[(w >> 12) & 15])
    # Integer pair loads/stores with signed scaled displacement.
    if w & 0x3e000000 == 0x28000000 and not w & (1 << 26) and (w >> 30) in (0, 2):
        mode = (w >> 23) & 3
        load = bool(w & (1 << 22))
        if not mode or (load and d == t) or (mode != 2 and n != 31 and n in (d, t)):
            raise ValueError("Unsupported or overlapping pair operands")
        off = signed((w >> 15) & 127, 7) * (bits // 8)
        mem = Mem(n, 0 if mode == 1 else off, writeback=None if mode == 2 else off)
        return (op("ldp", rd, mem, aux=dest(t)) if load
                else op("stp", mem, zero(d), zero(t)))
    # Size/opc, register extension, unscaled, scaled, pre- and post-index.
    if w & 0x3a000000 == 0x38000000 and not w & (1 << 26):
        width = 8 << (w >> 30)
        kind = (w >> 22) & 3
        if (width == 64 and kind >= 2) or (width == 32 and kind == 3):
            raise ValueError("Prefetch or reserved memory operation")
        if w & (1 << 24):
            mem = Mem(n, ((w >> 10) & 4095) * (width // 8))
        elif w & (1 << 21):
            option = (w >> 13) & 7
            if (w >> 10) & 3 != 2 or option not in (2, 3, 6, 7):
                raise ValueError("Invalid register offset")
            mem = Mem(n, index=None if m == 31 else m,
                      scale=width // 8 if w & (1 << 12) else 1,
                      extend={2:"u32", 3:"", 6:"s32", 7:""}[option])
        else:
            off = signed((w >> 12) & 511, 9)
            mode = (w >> 10) & 3
            if mode == 2 or (mode and n == d and n != 31):
                raise ValueError("Invalid memory writeback")
            mem = Mem(n, 0 if mode == 1 else off, writeback=off if mode else None)
        size = 64 if width == 64 or kind == 2 else 32
        if kind == 0:
            return op("mov", mem, zero(d), width=width, size=size)
        return op("sx" if kind >= 2 else "mov", rd, mem, width=width, size=size)
    raise ValueError("Unsupported instruction")
