"""Integer function IR shared by the two native code generators."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterator

MAX_CODE = 16384
MAX_INSNS = 4096
ABIS = {"aapcs64": (0, 1, 2, 3, 4, 5, 6, 7),
        "sysv": (7, 6, 2, 1, 8, 9), "win64": (1, 2, 8, 9)}
MASK = (1 << 64) - 1


def signed(value: int, bits: int) -> int:
    sign = 1 << (bits - 1)
    return (value ^ sign) - sign


@dataclass(frozen=True)
class Reg:
    index: int
    shift: str = ""
    amount: int = 0
    invert: bool = False
    extend: str = ""
    lane: int = 0


@dataclass(frozen=True)
class FloatReg:
    index: int


@dataclass(frozen=True)
class Mem:
    base: int | None
    displacement: int = 0
    index: int | None = None
    scale: int = 1
    extend: str = ""
    writeback: int | None = None
    rip: bool = False


Operand = Reg | FloatReg | Mem | int | None


@dataclass(frozen=True)
class Insn:
    pc: int
    size: int
    op: str
    bits: int = 64
    dst: Operand = None
    a: Operand = None
    b: Operand = None
    aux: Operand = None
    flags: bool = False
    condition: str = ""
    width: int = 0

    @property
    def next(self) -> int:
        return self.pc + self.size


@dataclass(frozen=True)
class Block:
    start: int
    end: int
    successors: tuple[int, ...]
    indirect: bool


@dataclass(frozen=True)
class Function:
    isa: str
    abi: str
    entry: int
    instructions: tuple[Insn, ...]
    blocks: tuple[Block, ...]

    def report(self) -> dict:
        return asdict(self)


def blocks(ops: tuple[Insn, ...], entry: int) -> Iterator[Block]:
    starts = {entry, ops[0].pc}
    valid = {i.pc for i in ops}
    if entry not in valid:
        raise ValueError("Entry is not an instruction boundary")
    control = {"jump", "branch", "call", "return", "cbz", "cbnz", "tbz", "tbnz"}
    for i in ops:
        if i.op in control:
            if isinstance(i.a, int):
                if i.a not in valid:
                    raise ValueError(f"Direct target {i.a:#x} outside decoded boundaries at {i.pc:#x}")
                starts.add(i.a)
            starts.add(i.next)
    if ops[-1].op not in ("return", "jump"):
        raise ValueError("Function falls through the end of the code range")
    for i in ops:
        if i.pc in starts:
            start = i.pc
        if i.next not in starts:
            continue
        successors = []
        if i.op in control and isinstance(i.a, int):
            successors.append(i.a)
        if i.op not in ("jump", "return"):
            successors.append(i.next)
        yield Block(start, i.next, tuple(dict.fromkeys(successors)),
                    i.op in control and not isinstance(i.a, int))


def decode(data: bytes, isa: str, abi: str | None = None,
           base: int = 0x1000, entry: int | None = None) -> Function:
    from . import a64_decode, x64_decode
    if isa not in ("arm64", "x86-64"):
        raise ValueError("Expected arm64 or x86-64")
    arm = isa == "arm64"
    if abi is None:
        abi = "aapcs64" if arm else "sysv"
    if abi not in ABIS or arm != (abi == "aapcs64"):
        raise ValueError("ABI does not match the selected ISA")
    if (not 0 < len(data) <= MAX_CODE or type(base) is not int
            or not 0 <= base <= MASK - len(data)
            or (arm and ((base | len(data)) & 3))):
        raise ValueError("Invalid code size, base or A64 alignment")
    entry = base if entry is None else entry
    if type(entry) is not int:
        raise ValueError("Invalid entry address")
    insns = []
    decoder = a64_decode.instructions if arm else x64_decode.instructions
    for insn in decoder(data, base):
        if len(insns) >= MAX_INSNS:
            raise ValueError("Exceeded 4096 instructions")
        insns.append(insn)
    ops = tuple(insns)
    return Function(isa, abi, entry, ops, tuple(blocks(ops, entry)))


def read_code(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular code file")
    with path.open("rb") as stream:
        return stream.read(MAX_CODE + 1)
