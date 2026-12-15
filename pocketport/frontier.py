"""Multi-platform research routes, bounded binary probes and original asset bridges."""
from __future__ import annotations
import hashlib
import math
import os
import struct
from pathlib import Path
from .aaa import inspect_executable
from .legacy_probe import inspect_legacy
from .skyrim.nif import Mesh, encode_mesh, MAX_VERTS, MAX_TRIANGLES

# Reference projects are investigation leads, not bundled dependencies.
# A platform profile is not a claim that its games can run.
PLATFORMS = {
    "old3ds": ("ARM11", "PICA200", "libctru/Citro3D", "https://github.com/devkitPro/libctru"),
    "new3ds": ("ARM11", "PICA200", "libctru/Citro3D; measured New-specific resources", "https://github.com/devkitPro/libctru"),
    "ps1": ("MIPS R3000A", "PS1 GPU", "BIOS, GTE, SPU, CD", "https://github.com/plaught-armor/ps-recomp"),
    "ps2": ("MIPS R5900 + IOP + VU", "GS", "EE/IOP/VU, DMA, GIF, GS", "https://github.com/PCSX2/pcsx2"),
    "ps3": ("Cell PPU + SPU", "RSX", "PPU/SPU, LV2, RSX", "https://github.com/sp00nznet/ps3recomp"),
    "ps4": ("x86-64", "GCN", "Orbis services, shader and resource semantics", "https://github.com/shadps4-emu/shadPS4"),
    "ps5": ("x86-64", "RDNA 2", "Prospero services, modern graphics and streaming", "https://github.com/InoriRus/Kyty"),
    "xbox": ("x86", "NV2A", "XBE, kernel, D3D8", "https://github.com/sp00nznet/xboxrecomp"),
    "xbox360": ("PowerPC Xenon", "Xenos", "XEX, VMX128, XAM, Xenos", "https://github.com/hedge-dev/XenonRecomp"),
    "xboxone": ("x86-64", "GCN", "Title services, graphics and application lifecycle", "https://github.com/microsoft/Xbox-GDK-Samples"),
    "switch": ("ARM64", "Maxwell", "Horizon services, NVN, input", "https://github.com/switchbrew/libnx"),
    "switch2": ("ARM64", "Ampere family", "New-generation services, graphics and ABI", "https://github.com/NeXoNetwork/NeXo2-emu"),
    "pc": ("x86/x86-64/ARM64", "varies", "OS ABI, graphics API and dependencies", "https://github.com/libsdl-org/SDL"),
    "gamecube": ("PowerPC Gekko", "GX", "DOL/REL, GX/TEV, DSP", "https://github.com/dolphin-emu/dolphin"),
    "wii": ("PowerPC Broadway", "GX", "DOL/REL, IOS, GX, DSP", "https://github.com/dolphin-emu/dolphin"),
    "wiiu": ("PowerPC Espresso", "GX2", "RPX/RPL, GX2, Cafe OS", "https://github.com/cemu-project/Cemu"),
    "psp": ("MIPS Allegrex", "GE", "PSP kernel, GE, audio", "https://github.com/hrydgard/ppsspp"),
    "gb": ("SM83", "DMG PPU", "MBC, PPU, interrupts, APU", "https://github.com/mgba-emu/mgba"),
    "gbc": ("SM83", "CGB PPU", "MBC, banking, palettes, APU", "https://github.com/mgba-emu/mgba"),
    "gba": ("ARM7TDMI", "GBA PPU", "ARM/Thumb, DMA, IRQ, PPU", "https://github.com/mgba-emu/mgba"),
    "snes": ("Ricoh 5A22 / 65C816", "SNES PPU", "PPU/APU, DMA/HDMA, mapper and optional enhancement chips; prefer existing game-specific C reconstructions", "https://github.com/snesrev/zelda3"),
    "n64": ("MIPS VR4300", "RDP", "RSP, RDP, OS and overlays", "https://github.com/N64Recomp/N64Recomp"),
}

def platform_matrix():
    return {"schema": 1, "platforms": [
        {"id": k, "cpu": v[0], "gpu": v[1], "services": v[2],
         "reference": v[3], "status": "research-profile"}
        for k, v in PLATFORMS.items()],
        "scope": "Source and destination research profiles; no game compatibility implied"}

def route(source, target, *, has_source=False):
    if source not in PLATFORMS or target not in PLATFORMS:
        raise ValueError("Unknown platform ID")
    if type(has_source) is not bool:
        raise ValueError("has_source must be boolean")
    a, b = PLATFORMS[source], PLATFORMS[target]
    routes = ["source-adaptation", "static-recompilation", "engine-reimplementation",
              "emulation-reference", "remote-streaming-separate"]
    if not has_source:
        routes.remove("source-adaptation")
        routes.insert(0, "locate-authorized-source")
    return {"source": source, "target": target, "source_cpu": a[0], "target_cpu": b[0],
            "source_gpu": a[1], "target_gpu": b[1], "source_services": a[2],
            "target_services": b[2], "references": list(dict.fromkeys([a[3], b[3]])),
            "routes_to_investigate": routes, "cpu_label_equal": a[0] == b[0],
            "gates": ["exact build hash and license", "ISA and ABI conformance",
                      "OS imports and graphics/audio/input mapping", "measured memory and streaming budget",
                      "build with real destination SDK", "reference gameplay and physical-device tests"],
            "status": "research-plan", "native_compatibility": "unverified"}

def _header(path, limit=4096):
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError("Expected a regular non-symlink file")
    with p.open("rb") as f:
        size = os.fstat(f.fileno()).st_size
        return f.read(limit), size

def probe(path):
    p = Path(path)
    h, n = _header(p)
    def result(fmt, candidates, **detail):
        return {"format": fmt, "platform_candidates": candidates, "file_bytes": n,
                "status": "header-inspected", "scope": "No loading, decryption, execution or compatibility verification", **detail}
    def require(condition):
        if not condition:
            raise ValueError("Invalid or truncated recognized header")
    if h[:4] == b"3DSX":
        require(len(h) >= 32)
        hs, rs, ver, flags, code, ro, data, bss = struct.unpack_from("<HH6I", h, 4)
        require(32 <= hs <= n and rs >= 8 and rs % 4 == 0 and data >= bss)
        require(code > 0 and hs + 3*rs + code + ro + data - bss <= n)
        return result("3DSX", ["old3ds", "new3ds"], code_bytes=code, rodata_bytes=ro,
                      initialized_data_bytes=data-bss, bss_bytes=bss, version=ver, flags=flags)
    if h[0x100:0x104] in (b"NCCH", b"NCSD"):
        require(len(h) >= 0x200)
        return result(h[0x100:0x104].decode(), ["old3ds", "new3ds"],
                      declared_media_units=struct.unpack_from("<I",h,0x104)[0])
    if h[:4] == b"XBEH":
        require(len(h) >= 0x178)
        return result("XBE", ["xbox"])
    if h[:4] in (b"XEX1", b"XEX2"):
        require(len(h) >= 24)
        return result(h[:4].decode(), ["xbox360"])
    if h[:4] == b"NSO0" or h[0x10:0x14] == b"NRO0":
        require(len(h) >= (0x100 if h[:4] == b"NSO0" else 0x80))
        return result("NSO" if h[:4] == b"NSO0" else "NRO", ["switch"],
                      note="Does not identify Switch 2 compatibility")
    if h[0x10:0x14] == b"OUN0":
        return result("OUN0 signature candidate", ["switch2"], status="signature-only")
    if h[:4] in (b"SCE\x00", b"\x4f\x15\x3d\x1d"):
        require(len(h) >= 32)
        return result("SELF/SCE signature candidate", ["ps3", "ps4", "ps5"], status="signature-only")
    if h[:4] == b"\x00PBP" or h[:4] == b"~PSP":
        require(len(h) >= 40)
        return result("PBP" if h[:4] == b"\x00PBP" else "PSP wrapper", ["psp"])
    if h.startswith(b"PS-X EXE") or h[:4] in (b"\x80\x37\x12\x40", b"\x37\x80\x40\x12", b"\x40\x12\x37\x80") or p.suffix.lower() == ".dol":
        x = inspect_legacy(p)
        candidates = {"psx":["ps1"], "n64":["n64"], "dol":["gamecube","wii"]}[x["format"]]
        return result(x["format"], candidates, legacy=x)
    if h.startswith((b"\x7fELF", b"MZ")):
        x = inspect_executable(p)
        return result(x["format"], [], executable=x,
                      note="CPU/header alone cannot establish console or ABI; RPX/RPL, PC and PS2 need platform-specific evidence")
    if p.suffix.lower() in (".gb", ".gbc"):
        require(len(h) >= 0x150 and n >= 32768 and n % 16384 == 0)
        check = 0
        for b in h[0x134:0x14d]:
            check = (check-b-1) & 255
        require(check == h[0x14d] and h[0x148] in (*range(9), 0x52, 0x53, 0x54))
        expected = {0x52:72, 0x53:80, 0x54:96}.get(h[0x148], 2 << h[0x148])
        require(n == expected * 16384)
        return result("GB header candidate", ["gbc"] if h[0x143] == 0xc0 else ["gb","gbc"],
                      header_checksum=check, cartridge_type=h[0x147], status="header-candidate")
    if p.suffix.lower() == ".gba":
        require(len(h) >= 0xc0 and h[0xb2] == 0x96)
        require((-sum(h[0xa0:0xbd])-0x19) & 255 == h[0xbd])
        return result("GBA header candidate", ["gba"], status="header-candidate")
    return result("unknown", [], status="unknown")

def rpf_header(path):
    """Inspect the public RPF7 header and declared TOC extent, never extract/decrypt."""
    h, n = _header(path,16)
    if len(h) != 16:
        raise ValueError("Truncated RPF header")
    if h[:4] in (b"RPF7", b"7FPR"):
        order = ">" if h[:4] == b"RPF7" else "<"
        count, names, tag = struct.unpack_from(order+"3I", h, 4)
        end = 16+16*count+names
        if not count or end > n:
            raise ValueError("Invalid RPF7 TOC extent")
        return {"format":"RPF7", "byte_order":"big" if order==">" else "little",
                "entries":count, "name_table_bytes":names, "toc_end":end,
                "encryption_tag":f"0x{tag:08x}", "file_bytes":n,
                "status":"header-inspected", "scope":"TOC and payload not read or decrypted"}
    if h[:4] in (b"RPF2",b"RPF3",b"2FPR",b"3FPR",b"RPF8",b"8FPR"):
        return {"format": "RPF"+chr(h[3] if h[:3]==b"RPF" else h[0]),
                "file_bytes":n, "status":"signature-only"}
    raise ValueError("Unknown RPF signature")

RAGE_TYPES = {".rpf":"archive", ".img":"archive", ".ydr":"model", ".ydd":"model",
              ".wdr":"model", ".wdd":"model", ".wft":"vehicle-model", ".yft":"vehicle-model",
              ".ytd":"texture", ".wtd":"texture", ".dds":"texture-export",
              ".ymap":"placement", ".ytyp":"archetype", ".wpl":"placement",
              ".ipl":"placement", ".ide":"archetype", ".ybn":"collision", ".wbn":"collision",
              ".ynv":"navigation", ".ycd":"animation", ".wad":"animation",
              ".ysc":"script", ".sco":"script", ".awc":"audio", ".obj":"mesh-export"}

def rage_inventory(directory, *, max_files=10000):
    root = Path(directory)
    if root.is_symlink() or not root.is_dir() or not 1 <= max_files <= 100000:
        raise ValueError("Expected regular directory and bounded file limit")
    groups, archives, scanned = {}, [], 0
    visited = 0
    for current, dirs, names in os.walk(root, followlinks=False):
        visited += 1
        if visited > max_files:
            raise ValueError("Directory budget exceeded")
        dirs[:] = sorted(d for d in dirs if not (Path(current)/d).is_symlink())
        for name in sorted(names):
            p=Path(current)/name
            if p.is_symlink() or not p.is_file():
                continue
            scanned += 1
            if scanned > max_files:
                raise ValueError("File budget exceeded")
            kind=RAGE_TYPES.get(p.suffix.lower())
            if kind is None:
                continue
            g=groups.setdefault(kind,{"files":0,"disk_bytes":0})
            g["files"]+=1
            g["disk_bytes"]+=p.stat().st_size
            if p.suffix.lower()==".rpf":
                try:
                    x=rpf_header(p)
                except ValueError as e:
                    x={"status":"unrecognized-or-invalid", "reason":str(e)}
                archives.append({"path":p.relative_to(root).as_posix(), **x})
    return {"status":"private-input-inventory", "scanned":scanned, "groups":groups,
            "archives":archives, "scope":"Loose/exported asset types and RPF headers only; disk bytes are not RAM or verified title identity"}

def obj_to_ppmg(source, destination):
    """Strict triangular OBJ v/vt/vn subset; no material/rig/scene reconstruction."""
    p, dest = Path(source), Path(destination)
    if p.is_symlink() or not p.is_file() or p.stat().st_size > 4*1024*1024:
        raise ValueError("Expected bounded local OBJ file")
    pos, uv, normal, vertices, triangles, keys = [], [], [], [], [], {}
    def index(s, seq):
        if not s or not s.isascii():
            raise ValueError("Missing OBJ index")
        i=int(s)
        if i <= 0 or i > len(seq):
            raise ValueError("Only existing positive OBJ indices are supported")
        return i-1
    for line in p.read_text(encoding="utf-8").splitlines():
        t=line.partition("#")[0].split()
        if not t: continue
        tag, vals=t[0],t[1:]
        if tag in ("v","vt","vn"):
            seq, count={"v":(pos,3),"vt":(uv,2),"vn":(normal,3)}[tag]
            if len(vals)!=count or len(seq)>=MAX_VERTS:
                raise ValueError("OBJ attribute count or budget exceeded")
            v=tuple(map(float,vals))
            if not all(math.isfinite(x) and abs(x)<=1e30 for x in v):
                raise ValueError("Invalid OBJ attribute")
            seq.append(v)
        elif tag=="f":
            if len(vals)!=3 or len(triangles)>=MAX_TRIANGLES:
                raise ValueError("Only bounded triangulated OBJ meshes are supported")
            tri=[]
            for spec in vals:
                parts=spec.split("/")
                if len(parts)!=3:
                    raise ValueError("OBJ faces require v/vt/vn")
                k=(index(parts[0],pos),index(parts[1],uv),index(parts[2],normal))
                if k not in keys:
                    if len(vertices)>=MAX_VERTS: raise ValueError("Expanded OBJ vertex budget exceeded")
                    keys[k]=len(vertices)
                    vertices.append(pos[k[0]]+normal[k[2]]+uv[k[1]])
                tri.append(keys[k])
            if len(set(tri))!=3: raise ValueError("Degenerate OBJ face")
            triangles.append(tuple(tri))
        elif tag not in ("o","g","s","usemtl","mtllib"):
            raise ValueError("Unsupported OBJ directive: "+tag)
    payload=encode_mesh(Mesh(tuple(vertices),tuple(triangles),0,0))
    with dest.open("xb") as f: f.write(payload)
    return {"status":"converted-static-geometry", "format":"PPMG v1", "vertices":len(vertices),
            "triangles":len(triangles), "sha256":hashlib.sha256(payload).hexdigest(),
            "scope":"Positions, normals, UVs and indices only; materials and transforms are not translated"}
