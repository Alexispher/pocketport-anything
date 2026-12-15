"""Read-only legacy executable/ROM identification; never a recompiler."""
from pathlib import Path
import struct


def inspect_legacy(path, kind="auto"):
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError("Expected a regular local file")
    length = p.stat().st_size
    with p.open("rb") as f:
        h = f.read(2048)
    if kind == "auto":
        if h.startswith(b"PS-X EXE"):
            kind = "psx"
        elif h[:4] in (b"\x80\x37\x12\x40", b"\x37\x80\x40\x12", b"\x40\x12\x37\x80"):
            kind = "n64"
        elif p.suffix.lower() == ".dol":
            kind = "dol"
        else:
            raise ValueError("Unknown legacy format; specify --format for DOL or inspect ELF/PE separately")
    result = {"status": "header-inspected", "format": kind, "file_bytes": length,
              "scope": "No executable recovery, translation, ABI or gameplay verification"}
    if kind == "psx":
        if len(h) < 2048 or not h.startswith(b"PS-X EXE"):
            raise ValueError("Invalid PS-X EXE header")
        pc, gp, addr, size = struct.unpack_from("<4I", h, 16)
        if not size or size > length - 2048 or addr + size > 2**32:
            raise ValueError("Invalid PS-X EXE payload range")
        return {**result, "architecture": "MIPS R3000A", "entry": pc, "gp": gp,
                "load_address": addr, "payload_bytes": size,
                "research": ["R3000A lifter", "GTE and delay slots", "BIOS/CD/SPU services", "GP0 to native renderer"]}
    if kind == "n64":
        orders = {b"\x80\x37\x12\x40": "big", b"\x37\x80\x40\x12": "byte-swapped", b"\x40\x12\x37\x80": "word-swapped"}
        if len(h) < 64 or h[:4] not in orders or length % 4:
            raise ValueError("Invalid N64 ROM header or alignment")
        order = orders[h[:4]]
        if order == "byte-swapped":
            h = bytes(h[i ^ 1] for i in range(64))
        elif order == "word-swapped":
            h = bytes(h[i ^ 3] for i in range(64))
        return {**result, "architecture": "MIPS VR4300 candidate", "byte_order": order,
                "entry": struct.unpack_from(">I", h, 8)[0],
                "research": ["exact ROM revision and symbols", "static recompilation", "RSP microcode and graphics runtime", "audio and save services"]}
    if kind == "dol":
        if len(h) < 256:
            raise ValueError("Truncated DOL header")
        offsets = struct.unpack_from(">18I", h, 0)
        addresses = struct.unpack_from(">18I", h, 0x48)
        sizes = struct.unpack_from(">18I", h, 0x90)
        bss, bss_size, entry = struct.unpack_from(">3I", h, 0xd8)
        sections = []
        for i, (off, addr, size) in enumerate(zip(offsets, addresses, sizes)):
            if not size:
                continue
            if off < 256 or off + size > length or addr + size > 2**32:
                raise ValueError("DOL section outside file or address space")
            if any(off < s["offset"] + s["size"] and s["offset"] < off + size for s in sections):
                raise ValueError("Overlapping DOL file sections")
            sections.append({"type": "text" if i < 7 else "data", "offset": off, "address": addr, "size": size})
        if bss + bss_size > 2**32 or not any(s["type"] == "text" and s["address"] <= entry < s["address"] + s["size"] for s in sections):
            raise ValueError("Invalid DOL BSS or entry point")
        return {**result, "architecture": "PowerPC candidate (GameCube/Wii)", "entry": entry,
                "bss_address": bss, "bss_bytes": bss_size, "sections": sections,
                "research": ["exact DOL/REL revision", "PowerPC lifter or source recovery", "big-endian guest memory", "GX graphics and DSP/OS services"]}
    raise ValueError("Unsupported legacy format")
