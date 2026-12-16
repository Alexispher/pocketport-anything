"""Community tool discovery and explicit, read-only integration planning."""
from __future__ import annotations
import hashlib
from pathlib import Path
import shutil

TOOLS = {
    "psx2ctr": {
        "url": "https://github.com/CheeserLPC/PSX2CTR",
        "platform": "ps1",
        "kind": "external-sdk",
        "credit": "CheeserLPC; suggested by Daggdroppen",
        "scope": "Static MIPS/GTE recompilation and native PAL; New 3DS first; retain title-specific inputs and overlays."
    },
    "rt64-3ds": {
        "url": "https://github.com/oneup03/rt64-3ds",
        "platform": "n64",
        "kind": "external-runtime",
        "credit": "oneup03",
        "scope": "N64ModernRuntime platform layer; review game patches, RSP/RDP, DSP and dependencies."
    },
    "3d-skills": {
        "url": "https://github.com/oneup03/3D-Skills",
        "platform": "any",
        "kind": "reference",
        "credit": "oneup03",
        "scope": "Stereo projection, depth/convergence and HUD guidance; desktop output modes are not portable verbatim."
    },
    "mcp-azahar": {
        "url": "https://www.npmjs.com/package/mcp-azahar",
        "platform": "any",
        "kind": "external-test",
        "credit": "Otherwise-Owl-5100",
        "scope": "Discover actual installed MCP tool schema before testing; no assumed commands."
    },
    "luma-remote": {
        "url": "https://github.com/affemitwaffe091/luma3ds-remote",
        "platform": "any",
        "kind": "external-test",
        "credit": "affemitwaffe0 / affemitwaffe091",
        "scope": "Optional isolated LAN only; unencrypted traffic; no automatic firmware installation."
    },
    "n64recomp": {
        "url": "https://github.com/N64Recomp/N64Recomp",
        "platform": "n64",
        "kind": "existing-recipe",
        "credit": "N64Recomp contributors",
        "scope": "Use existing reviewed recomp-n64 recipe; requires symbols and compatible runtime."
    },
    "xenonrecomp": {
        "url": "https://github.com/hedge-dev/XenonRecomp",
        "platform": "xbox360",
        "kind": "existing-recipe",
        "credit": "hedge-dev contributors",
        "scope": "Use existing recomp-xenon recipe; no complete ARM11 runtime."
    },
    "rea": {
        "url": "https://github.com/morluto/rea",
        "platform": "any",
        "kind": "external-analysis",
        "credit": "morluto and REA contributors",
        "scope": "Use existing REA workflow for authorized analysis; discover provider and evidence."
    },
    "luma3ds": {
        "url": "https://github.com/LumaTeam/Luma3DS",
        "platform": "any",
        "kind": "reference",
        "credit": "LumaTeam",
        "scope": "Optional GDB and Rosalina tooling; GPLv3 firmware remains separate."
    },
    "libctru": {
        "url": "https://github.com/devkitPro/libctru",
        "platform": "any",
        "kind": "native-dependency",
        "credit": "devkitPro contributors",
        "scope": "Native ARM11 services via installed SDK."
    },
    "citro3d": {
        "url": "https://github.com/devkitPro/citro3d",
        "platform": "any",
        "kind": "native-dependency",
        "credit": "devkitPro contributors",
        "scope": "PICA200 native renderer."
    },
    "citro2d": {
        "url": "https://github.com/devkitPro/citro2d",
        "platform": "any",
        "kind": "native-dependency",
        "credit": "devkitPro contributors",
        "scope": "GPU accelerated 2D and HUD."
    },
    "3ds-examples": {
        "url": "https://github.com/devkitPro/3ds-examples",
        "platform": "any",
        "kind": "reference",
        "credit": "devkitPro example authors",
        "scope": "Review individual examples and notices before reuse."
    }
}

def catalog(platform="any"):
    if platform not in {"any", "ps1", "n64", "xbox360"}:
        raise ValueError("unsupported community route")
    return {"status": "catalog_only", "platform": platform,
            "tools": {k: dict(v) for k, v in TOOLS.items()
                      if platform == "any" or v["platform"] in {"any", platform}}}

def inspect_local(tool, root):
    """Inspect a checkout without executing upstream code or following symlinks."""
    if tool not in TOOLS:
        raise ValueError("unknown community tool")
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("expected a local checkout directory")
    found = {}
    for name in ("README.md", "LICENSE", "LICENSE.md", "COPYING", "Makefile",
                 "CMakeLists.txt", "package.json", "pyproject.toml"):
        path = root / name
        if path.is_symlink() or not path.is_file():
            continue
        if path.stat().st_size > 2 * 1024 * 1024:
            raise ValueError("metadata exceeds inspection budget: " + name)
        with path.open("rb") as stream:
            data = stream.read(2 * 1024 * 1024 + 1)
        if len(data) > 2 * 1024 * 1024:
            raise ValueError("metadata exceeds inspection budget: " + name)
        found[name] = hashlib.sha256(data).hexdigest()
    return {"tool": tool, "status": "metadata_only", "files": found,
            "license_review_required": True, "execution_verified": False,
            "upstream_identity_verified": False}

def preflight():
    return {"status": "path_probe_only",
            "executables": {name: shutil.which(name) for name in
                ("arm-none-eabi-gcc", "arm-none-eabi-gdb", "make", "azahar",
                 "node", "npm", "python3", "tex3ds", "picasso", "N64Recomp", "XenonRecomp")},
            "execution_verified": False}
