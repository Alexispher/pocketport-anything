"""Opt-in external QA clients. No downloads, firmware changes or game claims."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

def regular(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError("expected regular file: " + str(p))
    return p.resolve()

def digest(path):
    with Path(path).open("rb") as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def run_logged(args, dest, timeout, env=None):
    with Path(dest).open("xb") as log:
        result = subprocess.run([str(x) for x in args], stdout=log,
                                stderr=subprocess.STDOUT, timeout=timeout,
                                env=env, check=False)
    return result.returncode

def azahar_test(binary, app, sequence, out, *, elf=None, trusted=False, timeout=120):
    """Launch a separate named session and run a reviewed upstream sequence."""
    if not trusted:
        raise ValueError("explicit trust and isolated emulator network required")
    if not 1 <= timeout <= 900:
        raise ValueError("timeout out of range")
    binary, app, sequence = map(regular, (binary, app, sequence))
    if app.suffix.lower() != ".3dsx":
        raise ValueError("expected .3dsx")
    elf = regular(elf) if elf else None
    out = Path(out).absolute()
    out.mkdir(parents=False, exist_ok=False)
    session = "ppa-" + uuid.uuid4().hex
    report = {"provider": "mcp-azahar", "session": session,
              "app_sha256": digest(app), "sequence_sha256": digest(sequence),
              "tool_sha256": digest(binary), "hardware_verified": False,
              "status": "failed", "returncode": 1}
    if elf:
        report["elf_sha256"] = digest(elf)
    with tempfile.TemporaryDirectory(prefix="ppa-azahar-") as state:
        env = dict(os.environ, MCP_AZAHAR_STATE_DIR=state, MCP_AZAHAR_SESSION=session)
        prefix = [binary, "--session", session]
        launch = prefix + ["launch", app] + (["--elf", elf] if elf else [])
        try:
            rc = run_logged(launch, out / "launch.log", timeout, env)
            report["launch_returncode"] = rc
            if rc == 0:
                rc = run_logged(prefix + ["sequence", sequence, "--json"], out / "sequence.log", timeout, env)
                report["sequence_returncode"] = rc
                if rc == 0:
                    report["status"] = "sequence_exit_zero"
                report["returncode"] = rc
        finally:
            try:
                rc = run_logged(prefix + ["stop"], out / "stop.log", 30, env)
                report["stop_returncode"] = rc
                if rc != 0:
                    report.update(status="cleanup_failed", returncode=1)
            finally:
                (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report

def luma_snapshot(bridge, out, *, trusted=False, timeout=30):
    """Use existing user configuration; only ping/info/screenshots, no writes to console."""
    if not trusted:
        raise ValueError("explicit trust and authorized isolated LAN required")
    if not 1 <= timeout <= 120:
        raise ValueError("timeout out of range")
    bridge = regular(bridge)
    out = Path(out).absolute()
    out.mkdir(parents=False, exist_ok=False)
    report = {"provider": "luma3ds-remote", "tool_sha256": digest(bridge),
              "status": "failed", "returncode": 1, "gameplay_verified": False}
    for cmd in ("ping", "info", "shot"):
        args = [sys.executable, bridge, cmd]
        if cmd == "shot":
            args += ["both", "-o", out / "screens.png"]
        rc = run_logged(args, out / (cmd + ".log"), timeout)
        if rc:
            report["returncode"] = rc
            break
    else:
        png = out / "screens.png"
        if png.is_file() and not png.is_symlink():
            with png.open("rb") as stream:
                valid = stream.read(8) == b"\x89PNG\r\n\x1a\n"
            if valid:
                report.update(status="snapshot_captured", returncode=0,
                              screenshot_sha256=digest(png))
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
