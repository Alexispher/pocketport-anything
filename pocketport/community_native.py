"""Bounded stereo geometry helpers and RT64 native build orchestration."""
from __future__ import annotations
import math
from pathlib import Path
import subprocess
from .community_qa import digest, regular, run_logged

def stereo_shift(depth, convergence, separation, width=400, slider=1.0, limit=12.0):
    """Return symmetric per-eye pixel shifts; depth and convergence share units."""
    vals = (depth, convergence, separation, width, slider, limit)
    if not all(math.isfinite(v) for v in vals):
        raise ValueError("finite stereo inputs required")
    if depth <= 0 or convergence <= 0 or width <= 0 or limit < 0:
        raise ValueError("invalid stereo geometry")
    if not 0 <= slider <= 1 or not 0 <= separation <= 1:
        raise ValueError("invalid normalized stereo setting")
    raw = separation * slider * (convergence / depth - 1) * width / 2
    shift = max(-limit, min(limit, raw))
    return {"left_px": shift, "right_px": -shift,
            "clamped": abs(raw) > limit, "status": "geometry_only"}

def rt64_build(cmake, source, toolchain, out, *, trusted=False, timeout=900):
    """Build an existing reviewed game platform project, not generate a port."""
    if not trusted:
        raise ValueError("explicit trust required for external CMake project")
    if not 1 <= timeout <= 3600:
        raise ValueError("invalid timeout")
    cmake, toolchain = regular(cmake), regular(toolchain)
    source = Path(source).resolve(strict=True)
    regular(source / "CMakeLists.txt")
    out = Path(out).absolute()
    out.mkdir(exist_ok=False)
    build = out / "build"
    result = {"status": "configure_failed", "returncode": 1,
              "cmake_sha256": digest(cmake), "toolchain_sha256": digest(toolchain),
              "gameplay_verified": False}
    rc = run_logged([cmake, "-S", source, "-B", build,
                     "-DCMAKE_TOOLCHAIN_FILE=" + str(toolchain)],
                    out / "configure.log", timeout)
    result["returncode"] = rc
    if rc:
        return result
    rc = run_logged([cmake, "--build", build, "--parallel", "2"], out / "build.log", timeout)
    result.update(status="build_exit_zero" if rc == 0 else "build_failed", returncode=rc)
    if rc == 0:
        artifacts = {}
        for p in build.rglob("*.3dsx"):
            if p.is_symlink() or not p.is_file():
                continue
            with p.open("rb") as stream:
                if stream.read(4) == b"3DSX":
                    artifacts[str(p.relative_to(build))] = digest(p)
        result["artifacts"] = artifacts
        if not artifacts:
            result.update(status="no_3dsx_artifact", returncode=1)
    return result
