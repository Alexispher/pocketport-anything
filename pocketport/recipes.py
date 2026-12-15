"""Explicitly trusted, resumable file conversion recipes. No sandbox or downloader."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .resource_pack import _json_file, _source

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
FILE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
TOKEN = re.compile(r"\{(in|out):([A-Za-z0-9_-]+)\}\Z")


def _hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _key(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True).encode()).hexdigest()


def _names(value):
    return isinstance(value, dict) and all(NAME.fullmatch(k) for k in value)


def _verify(folder, key, outputs):
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Unsafe cache entry")
    receipt = _json_file(folder / "receipt.json")
    files = folder / "files"
    if files.is_symlink() or not files.is_dir() or not isinstance(receipt, dict) or receipt.get("key") != key:
        raise ValueError("Invalid cache receipt")
    records = receipt.get("outputs")
    if not isinstance(records, dict) or set(records) != set(outputs) or {p.name for p in files.iterdir()} != set(outputs.values()):
        raise ValueError("Cache output contract mismatch")
    result = {}
    for name, filename in outputs.items():
        p = files / filename
        if p.is_symlink() or not p.is_file() or not p.stat().st_size:
            raise ValueError("Missing or unsafe output: " + filename)
        digest = _hash(p)
        if records[name] != {"filename": filename, "sha256": digest, "bytes": p.stat().st_size}:
            raise ValueError("Cache integrity mismatch: " + filename)
        result[name] = p
    return result


def run_recipe(manifest: Path, source: Path, cache: Path, *, trusted: bool = False) -> dict:
    if not trusted:
        raise ValueError("External commands require --execute-trusted-tools; no sandbox is provided")
    recipe = _json_file(Path(manifest))
    if not isinstance(recipe, dict) or set(recipe) != {"environment_id", "steps"}:
        raise ValueError("Expected environment_id and steps")
    env = recipe["environment_id"]
    steps = recipe["steps"]
    if not isinstance(env, str) or not 1 <= len(env) <= 256 or not isinstance(steps, list) or not 1 <= len(steps) <= 256:
        raise ValueError("Invalid environment_id or step count")
    source, cache = Path(source), Path(cache)
    if source.is_symlink() or cache.is_symlink():
        raise ValueError("Symlinked roots are unsupported")
    source, cache = source.resolve(strict=True), cache.resolve()
    if not source.is_dir() or cache == source or source in cache.parents or cache in source.parents:
        raise ValueError("Use separate source and cache directories")
    # Validate the whole recipe before executing any tools.
    known = {}
    for step in steps:
        if not isinstance(step, dict) or set(step) != {"id", "tool", "args", "inputs", "outputs", "timeout"}:
            raise ValueError("Invalid step schema")
        sid, tool, args, ins, outs, timeout = (step[k] for k in ("id", "tool", "args", "inputs", "outputs", "timeout"))
        if not isinstance(sid, str) or not NAME.fullmatch(sid) or sid in known or not isinstance(tool, str) or not tool or "\0" in tool:
            raise ValueError("Invalid or duplicate step ID/tool")
        if not _names(ins) or not _names(outs) or not 1 <= len(outs) <= 256 or len(ins) > 256:
            raise ValueError("Invalid input/output names")
        if any(not isinstance(v, str) or not FILE.fullmatch(v) or v.endswith('.') or v.split('.')[0].upper() in {"CON", "PRN", "AUX", "NUL", *[f"COM{i}" for i in range(1,10)], *[f"LPT{i}" for i in range(1,10)]} for v in outs.values()):
            raise ValueError("Outputs must be portable single file names")
        if len({v.casefold() for v in outs.values()}) != len(outs):
            raise ValueError("Duplicate output filenames")
        for ref in ins.values():
            if not isinstance(ref, str):
                raise ValueError("Invalid input reference")
            if ref.startswith("source:"):
                _source(source, ref[7:])
            elif ref.count(":") == 1:
                parent, name = ref.split(":")
                if parent not in known or name not in known[parent]:
                    raise ValueError("Input must refer to an earlier step output")
            else:
                raise ValueError("Invalid input reference")
        if not isinstance(args, list) or len(args) > 256 or any(not isinstance(a, str) or len(a)>8192 or "\0" in a for a in args) or type(timeout) is not int or not 1 <= timeout <= 3600:
            raise ValueError("Invalid arguments or timeout")
        used = set()
        for a in args:
            match = TOKEN.fullmatch(a)
            if match:
                kind, name = match.groups()
                if name not in (ins if kind == "in" else outs):
                    raise ValueError("Unknown argument placeholder")
                used.add((kind, name))
            elif "{" in a or "}" in a:
                raise ValueError("Placeholders must occupy a complete argument")
        if used != ({("in", k) for k in ins} | {("out", k) for k in outs}):
            raise ValueError("Every declared input/output must be passed explicitly")
        known[sid] = outs
    cache.mkdir(parents=True, exist_ok=True)
    lock = cache / ".recipe-lock"
    lock.mkdir()  # exclusive; concurrent runs refused, stale lock requires manual review
    completed = {}
    report = []
    try:
        for step in steps:
            sid = step["id"]
            exe = shutil.which(step["tool"])
            if not exe:
                raise ValueError("Tool not installed: " + step["tool"])
            tool = Path(exe).resolve(strict=True)
            tool_digest = _hash(tool)
            inputs = {}
            for name, ref in step["inputs"].items():
                if ref.startswith("source:"):
                    inputs[name] = _source(source, ref[7:])
                else:
                    parent, output = ref.split(":")
                    inputs[name] = completed[parent][output]
            fingerprints = {k: {"path": str(v), "sha256": _hash(v)} for k, v in inputs.items()}
            key = _key({"schema": 1, "environment": env, "step": step, "tool_path": str(tool),
                        "tool_sha256": tool_digest, "inputs": fingerprints})
            dest = cache / key
            if dest.exists() or dest.is_symlink():
                result = _verify(dest, key, step["outputs"])
                status = "reused"
            else:
                with tempfile.TemporaryDirectory(prefix="stage-", dir=cache) as tmp:
                    stage = Path(tmp)
                    files = stage / "files"
                    files.mkdir()
                    argv = [str(tool)]
                    for a in step["args"]:
                        m = TOKEN.fullmatch(a)
                        if m:
                            kind, name = m.groups()
                            a = str(inputs[name] if kind == "in" else files / step["outputs"][name])
                        argv.append(a)
                    with (stage / "tool.log").open("wb") as log:
                        run = subprocess.run(argv, cwd=files, stdout=log, stderr=subprocess.STDOUT,
                                             timeout=step["timeout"], check=False)
                    if run.returncode:
                        with (stage / "tool.log").open("rb") as log:
                            log.seek(max(0, (stage / "tool.log").stat().st_size - 4096))
                            tail = log.read().decode("utf-8", errors="replace")
                        raise RuntimeError(f"Step {sid} failed with exit code {run.returncode}; no cache entry published\n{tail}")
                    if _hash(tool) != tool_digest or any(_hash(p) != fingerprints[k]["sha256"] for k,p in inputs.items()):
                        raise ValueError("Tool or input changed during conversion")
                    records = {}
                    for name, filename in step["outputs"].items():
                        p = files / filename
                        if p.is_symlink() or not p.is_file() or not p.stat().st_size:
                            raise ValueError("Missing or unsafe output: " + filename)
                        records[name] = {"filename": filename, "sha256": _hash(p), "bytes": p.stat().st_size}
                    (stage / "receipt.json").write_text(json.dumps({"key": key, "outputs": records}, sort_keys=True), encoding="utf-8")
                    _verify(stage, key, step["outputs"])
                    stage.rename(dest)
                result = _verify(dest, key, step["outputs"])
                status = "built"
            completed[sid] = result
            report.append({"id": sid, "key": key, "status": status, "tool_sha256": tool_digest,
                           "outputs": {k: str(v) for k,v in result.items()}})
        for row in report:
            _verify(cache / row["key"], row["key"], known[row["id"]])
        return {"status": "recipe-complete", "steps": report,
                "note": "Trusted local tools; file integrity only, not hermetic or game validation."}
    finally:
        lock.rmdir()
