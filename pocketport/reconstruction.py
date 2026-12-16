"""Run a reviewed external native reconstruction, with private output and evidence."""
from pathlib import Path
import json
import shutil
import subprocess
from .community_qa import digest, regular, run_logged

def reconstruct_ds(checkout, out, *, game=None, runtime_only=False, trusted=False, timeout=3600):
    if not trusted:
        raise ValueError("review the upstream revision and license; explicit trust required")
    if bool(game) == bool(runtime_only):
        raise ValueError("choose a local Remastered installation or runtime-only")
    if not 1 <= timeout <= 14400:
        raise ValueError("invalid timeout")
    root = Path(checkout).resolve(strict=True)
    launcher = regular(root / "build.sh")
    verifier = regular(root / "tools/build_system/verify_dist.py")
    out = Path(out).absolute()
    if out.resolve().is_relative_to(root):
        raise ValueError("output must be outside upstream checkout")
    args = ["sh", launcher]
    if runtime_only:
        args.append("--runtime-only")
    else:
        game = Path(game).resolve(strict=True)
        regular(game / "DarkSoulsRemastered.exe")
        if out.resolve().is_relative_to(game) or root.is_relative_to(game):
            raise ValueError("keep output and checkout outside game installation")
        args.append(game)
    out.mkdir(parents=False, exist_ok=False)
    dist = out / "dist"
    args += ["--output", dist]
    report = {"provider": "DarkSouls3DS", "status": "build_failed", "returncode": 1,
              "mode": "runtime-only" if runtime_only else "local-game",
              "launcher_sha256": digest(launcher), "verifier_sha256": digest(verifier),
              "gameplay_verified": False, "hardware_verified": False}
    try:
        rc = run_logged(args, out / "build.log", timeout)
        report["returncode"] = rc
        if rc:
            return report
        artifact = dist / "DarkSouls3DS.3dsx"
        if not artifact.is_file() or artifact.is_symlink():
            report.update(status="missing_artifact", returncode=1)
            return report
        with artifact.open("rb") as stream:
            valid = stream.read(4) == b"3DSX"
        if not valid:
            report.update(status="invalid_artifact", returncode=1)
            return report
        rc = run_logged([shutil.which("python3") or "python3", verifier, dist],
                        out / "verify.log", min(timeout, 600))
        report.update(status="upstream_verified_build" if rc == 0 else "verification_failed",
                      returncode=rc, artifact_sha256=digest(artifact))
        return report
    finally:
        (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
