"""Long-mode integer decoder with explicit register, immediate and SIB operands."""
from .function_ir import FloatReg, Insn, MASK, Mem, Reg

CC = "vs vc cs cc eq ne be a mi pl pe po lt ge le gt".split()
ALU = ("add", "or", "adc", "sbb", "and", "sub", "xor", "cmp")


class Reader:
    def __init__(self, data, base):
        self.data, self.base, self.pos = data, base, 0

    def read(self, count=1, sign=False):
        end = self.pos + count
        if end > len(self.data):
            raise ValueError("Truncated operand")
        value = int.from_bytes(self.data[self.pos:end], "little", signed=sign)
        self.pos = end
        return value

    def modrm(self, rex):
        byte = self.read()
        mode, group, rm = byte >> 6, (byte >> 3) & 7, byte & 7
        reg = Reg(group + (8 if rex & 4 else 0))
        ext = 8 if rex & 1 else 0
        if mode == 3:
            return group, reg, Reg(rm + ext)
        base, index, scale, rip = rm + ext, None, 1, False
        if rm == 4:
            sib = self.read()
            scale = 1 << (sib >> 6)
            i, b = (sib >> 3) & 7, sib & 7
            if i != 4 or rex & 2:
                index = i + (8 if rex & 2 else 0)
            base = None if b == 5 and not mode else b + ext
        elif rm == 5 and not mode:
            base, rip = None, True
        length = 4 if mode == 2 or base is None else int(mode == 1)
        disp = self.read(length, True) if length else 0
        return group, reg, Mem(base, disp, index, scale, rip=rip)

    def one(self):
        start = self.pos
        pc = self.base + start
        code = self.read()
        prefix = 0
        if code in (0xf2, 0xf3, 0x66):
            prefix, code = code, self.read()
        rex = 0
        if 0x40 <= code <= 0x4f:
            rex, code = code, self.read()
        bits = 64 if rex & 8 else (16 if prefix == 0x66 else 32)
        low = Reg((code & 7) + (8 if rex & 1 else 0))

        def op(name, *args, size=None, **kw):
            if self.pos - start > 15 or name is None:
                raise ValueError("Invalid or unsupported operation")
            return Insn(pc, self.pos - start, name, bits if size is None else size, *args, **kw)

        def target(length):
            delta = self.read(length, True)
            return (self.base + self.pos + delta) & MASK

        def alu(name, left, right):
            return op(name, None if name in ("cmp", "test") else left, left, right, flags=True)

        def byte_reg(r):
            if isinstance(r, Reg) and not rex and 4 <= r.index < 8:
                return Reg(r.index-4, lane=8)
            return r

        if prefix in (0xf2,0xf3) or (code == 0x0f and (
              self.data[self.pos:self.pos+1] == b"\x2e" or
              prefix == 0x66 and self.data[self.pos:self.pos+1] in (b"\x6e",b"\x7e"))):
            if code != 0x0f:
                raise ValueError("Unsupported instruction prefix")
            sub = self.read()
            group, reg, rm = self.modrm(rex)
            vec = FloatReg(reg.index)
            src = FloatReg(rm.index) if isinstance(rm, Reg) else rm
            if prefix == 0x66 and sub in (0x6e, 0x7e):
                return op("fmov", vec, rm, size=64 if rex & 8 else 32) if sub == 0x6e else op("fmov", rm, vec, size=64 if rex & 8 else 32)
            if prefix in (0, 0x66) and sub == 0x2e:
                return op("fcmp", a=vec, b=src, flags=True, size=64 if prefix else 32)
            if prefix not in (0xf2, 0xf3):
                raise ValueError("Expected scalar floating point operation")
            width = 32 if prefix == 0xf3 else 64
            if sub in (0x10, 0x11):
                return op("fmov", vec, src, size=width) if sub == 0x10 else op("fmov", src, vec, size=width)
            if sub in (0x58, 0x59, 0x5c, 0x5e):
                return op({0x58:"fadd", 0x59:"fmul", 0x5c:"fsub", 0x5e:"fdiv"}[sub],
                          vec, vec, src, size=width)
            raise ValueError("Unsupported scalar floating point operation")
        if prefix == 0x66 and code in (0xc3,0xc2,0xc9,0x68,0x6a,0xe8,0xe9,0xeb,0xff,
                                         *range(0x50,0x60), *range(0x70,0x80)):
            raise ValueError("Unsupported 16-bit control/stack operand")
        if code == 0x90 and not rex & 1:
            return op("nop")
        if code in (0xc3, 0xc2):
            return op("return", b=self.read(2) if code == 0xc2 else 0, size=64)
        if code == 0xc9:
            return op("leave", size=64)
        if 0x50 <= code < 0x58:
            return op("push", a=low, size=64)
        if 0x58 <= code < 0x60:
            return op("pop", dst=low, size=64)
        if code in (0x68, 0x6a):
            return op("push", a=self.read(1 if code == 0x6a else 4, True), size=64)
        if 0xb0 <= code <= 0xb7:
            return op("mov", byte_reg(low), self.read(), size=8)
        if 0xb8 <= code <= 0xbf:
            return op("mov", low, self.read(bits // 8))
        if code in (0xe8, 0xe9, 0xeb):
            return op("call" if code == 0xe8 else "jump", a=target(1 if code == 0xeb else 4), size=64)
        if 0x70 <= code <= 0x7f:
            return op("branch", a=target(1), condition=CC[code & 15])
        if code < 0x40 and code & 7 in (4,5):
            if code & 7 == 4:
                bits=8
            return alu(ALU[code >> 3], Reg(0), self.read(min(bits//8,4), True))
        if code == 0xa9:
            return alu("test", Reg(0), self.read(min(bits//8,4), True))
        if code == 0x0f:
            sub = self.read()
            if 0x80 <= sub <= 0x8f:
                return op("branch", a=target(4), condition=CC[sub & 15])
            group, reg, rm = self.modrm(rex)
            if sub == 0x1f and not group:
                return op("nop")
            if sub == 0xaf:
                return alu("imul", reg, rm)
            if 0x40 <= sub <= 0x4f:
                return op("sel", reg, rm, reg, condition=CC[sub & 15])
            if 0x90 <= sub <= 0x9f and group == 0:
                return op("setcc", byte_reg(rm), size=8, condition=CC[sub & 15])
            if sub in (0xb6, 0xb7, 0xbe, 0xbf):
                width = 16 if sub & 1 else 8
                if width == 8:
                    rm = byte_reg(rm)
                return op("sx" if sub & 8 else "zx", reg, rm, width=width)
            raise ValueError(f"Unsupported 0F {sub:02x}")
        group, reg, rm = self.modrm(rex)
        if code in (0x88,0x8a):
            reg,rm=byte_reg(reg),byte_reg(rm)
            return op("mov", reg, rm, size=8) if code == 0x8a else op("mov", rm,reg,size=8)
        if code == 0xc6 and group == 0:
            return op("mov",byte_reg(rm),self.read(),size=8)
        if code in (0x89, 0x8b):
            return op("mov", reg, rm) if code == 0x8b else op("mov", rm, reg)
        if code == 0x63 and bits == 64:
            return op("sx", reg, rm, width=32)
        if code == 0x8d and isinstance(rm, Mem):
            return op("lea", reg, rm)
        if code == 0xc7 and group == 0:
            return op("mov", rm, self.read(min(bits//8,4), True))
        if code == 0x84:
            bits=8
            return alu("test",byte_reg(rm),byte_reg(reg))
        if code == 0x85:
            return alu("test", rm, reg)
        if code < 0x40 and code & 7 in (0,2):
            bits=8
            reg,rm=byte_reg(reg),byte_reg(rm)
            return alu(ALU[code >> 3],reg,rm) if code & 2 else alu(ALU[code >> 3],rm,reg)
        if code < 0x40 and code & 7 in (1, 3):
            return alu(ALU[code >> 3], reg, rm) if code & 2 else alu(ALU[code >> 3], rm, reg)
        if code in (0x80,0x81,0x83):
            if code == 0x80:
                bits=8
                rm=byte_reg(rm)
            return alu(ALU[group],rm,self.read(1 if code==0x83 else min(bits//8,4),True))
        if code in (0x69, 0x6b):
            return op("imul", reg, rm, self.read(1 if code == 0x6b else min(bits//8,4), True), flags=True)
        if code == 0xf7:
            if group == 0:
                return alu("test", rm, self.read(min(bits//8,4), True))
            if group == 2:
                return op("not", rm, rm)
            if group == 3:
                return op("sub", rm, 0, rm, flags=True)
        if code == 0xff:
            if group in (0, 1):
                return alu("inc" if group == 0 else "dec", rm, 1)
            if group in (2, 4, 6):
                return op({2:"call", 4:"jump", 6:"push"}[group], a=rm, size=64)
        if bits>=32 and code in (0xd1, 0xd3, 0xc1) and group in (4, 5, 7):
            count = self.read() if code == 0xc1 else (1 if code == 0xd1 else Reg(1))
            return alu({4:"lsl", 5:"lsr", 7:"asr"}[group], rm, count)
        raise ValueError(f"Unsupported opcode {code:02x} group {group}")


def instructions(data, base):
    reader = Reader(data, base)
    while reader.pos < len(data):
        pc = base + reader.pos
        try:
            yield reader.one()
        except ValueError as exc:
            raise ValueError(f"x86-64 {pc:#x}: {exc}") from exc
