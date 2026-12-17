"""Explicit, privacy-preserving update checks for official PPA Git checkouts."""
from __future__ import annotations

from pathlib import Path
import subprocess

UPSTREAM = "https://github.com/Alexispher/pocketport-anything.git"
OFFICIAL_REMOTES = {
    UPSTREAM.lower(), UPSTREAM[:-4].lower(),
    "git@github.com:alexispher/pocketport-anything.git",
    "ssh://git@github.com/alexispher/pocketport-anything.git",
}


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True,
        timeout=90, check=False,
    )
    if result.returncode:
        raise RuntimeError("Git command failed: " + args[0] + ". " + result.stderr.strip())
    return result.stdout.strip()


def _checkout(root: Path) -> None:
    if not (root / ".git").exists():
        raise ValueError("Use an official PPA Git checkout. For other installs, reinstall from your trusted source.")
    if Path(_git(root, "rev-parse", "--show-toplevel")).resolve() != root.resolve():
        raise ValueError("Not the root of the PPA checkout.")
    if _git(root, "remote", "get-url", "origin").lower() not in OFFICIAL_REMOTES:
        raise ValueError("Origin is not the official PPA repository; update your fork manually.")


def _clean_main(root: Path) -> None:
    if _git(root, "branch", "--show-current") != "main":
        raise ValueError("Automatic updates require the main branch. Other branches are untouched.")
    if _git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Local changes or untracked files exist. Commit or back them up before updating.")


def check_update(root: Path) -> dict:
    _checkout(root)
    local = _git(root, "rev-parse", "HEAD")
    response = _git(root, "ls-remote", "--exit-code", UPSTREAM, "refs/heads/main")
    fields = response.split()
    if len(fields) != 2 or fields[1] != "refs/heads/main" or len(fields[0]) not in (40, 64):
        raise ValueError("Unexpected upstream response.")
    remote = fields[0]
    if any(c not in "0123456789abcdef" for c in remote):
        raise ValueError("Invalid upstream commit hash.")
    return {
        "status": "up-to-date" if local == remote else "different-revision",
        "local": local, "upstream": remote,
        "message": "Run pocketport update for a safe fast-forward if eligible." if local != remote else "Already current.",
    }


def update(root: Path) -> dict:
    _checkout(root)
    _clean_main(root)
    before = _git(root, "rev-parse", "HEAD")
    _git(root, "fetch", "--no-tags", UPSTREAM, "refs/heads/main")
    target = _git(root, "rev-parse", "FETCH_HEAD")
    _clean_main(root)
    if _git(root, "rev-parse", "HEAD") != before:
        raise RuntimeError("HEAD changed during fetch; no update applied.")
    if before != target:
        _git(root, "merge", "--ff-only", "--no-overwrite-ignore", target)
    after = _git(root, "rev-parse", "HEAD")
    return {
        "status": "updated" if after != before else ("up-to-date" if after == target else "local-ahead"),
        "before": before, "after": after, "upstream": target,
        "message": "Source checkout only. If installed non-editably, reinstall it explicitly. Restart PPA before running other commands.",
    }
