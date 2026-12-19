"""Local, format-agnostic pack and deterministic event evidence checks."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath

MAX_JSON = 4 * 1024 * 1024
MAX_ASSETS = 32768
MAX_BYTES = 16 * 1024**3
ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def _json(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_JSON + 1)
    if len(raw) > MAX_JSON:
        raise ValueError("JSON exceeds 4 MiB")
    def invalid(value):
        raise ValueError(f"nonfinite JSON number: {value}")
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=invalid)


def _obj(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    return value


def _id(value, label):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError(f"invalid {label}")
    return value


def _int(value, label, lo=0, hi=MAX_BYTES):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"invalid {label}")
    return value


def _schema(data):
    if type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("schema must be 1")


def _asset(root, relative):
    if not isinstance(relative, str) or not relative or len(relative) > 512 or "\\" in relative or ":" in relative:
        raise ValueError("invalid asset path")
    parts = relative.split("/")
    if any(p in ("", ".", "..") for p in parts) or PurePosixPath(relative).is_absolute():
        raise ValueError("path must stay inside the pack")
    p = root
    for component in parts:
        p = p / component
        if p.is_symlink():
            raise ValueError("symlink in asset path")
    if not p.is_file():
        raise ValueError("missing or nonregular asset")
    return p


def _digest(path, limit):
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            size += len(chunk)
            if size > limit:
                raise ValueError("asset exceeds declared/bounded size")
            h.update(chunk)
    return size, h.hexdigest()


def audit_pack(contract_path, manifest_path, root):
    """Check an independent engine contract against packed files, without modification."""
    contract = _obj(_json(contract_path), "contract")
    manifest = _obj(_json(manifest_path), "manifest")
    _schema(contract); _schema(manifest)
    abi = _id(contract.get("pack_abi"), "engine pack ABI")
    actual_abi = _id(manifest.get("pack_abi"), "manifest pack ABI")
    formats = _obj(contract.get("formats"), "formats")
    requirements = _obj(contract.get("required"), "required")
    assets = _obj(manifest.get("assets"), "assets")
    if not requirements or not formats or len(assets) > MAX_ASSETS or len(requirements) > MAX_ASSETS:
        raise ValueError("empty contract or excessive assets")
    rules = {}
    for role, rule in formats.items():
        _id(role, "role")
        rule = _obj(rule, "format rule")
        fmt = _id(rule.get("format"), "format")
        versions = rule.get("versions")
        if not isinstance(versions, list) or not versions or len(versions) > 128:
            raise ValueError("versions must be a nonempty list")
        versions = {_int(v, "format version", 1, 2**31-1) for v in versions}
        magic = rule.get("magic_hex", "")
        if not isinstance(magic, str) or len(magic) > 128 or len(magic) % 2 or not re.fullmatch(r"[0-9a-fA-F]*", magic):
            raise ValueError("invalid magic_hex")
        rules[role] = (fmt, versions, bytes.fromhex(magic))
    findings = []
    def issue(code, asset=None, **detail):
        findings.append({"code": code, "asset": asset, **detail})
    if abi != actual_abi:
        issue("pack_abi_mismatch", expected=abi, actual=actual_abi)
    for key, role in requirements.items():
        _id(key, "asset id"); _id(role, "required role")
        if role not in rules:
            raise ValueError("required role absent from format contract")
        if key not in assets:
            issue("missing_required_asset", key, role=role)
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("pack root must be a directory")
    checked_bytes = 0
    paths = set()
    for key, record in sorted(assets.items()):
        _id(key, "asset id"); record = _obj(record, "asset record")
        role = _id(record.get("role"), "asset role")
        fmt = _id(record.get("format"), "asset format")
        version = _int(record.get("version"), "asset version", 1, 2**31-1)
        size = _int(record.get("size"), "asset size", 1)
        digest = record.get("sha256")
        if not isinstance(digest, str) or not SHA.fullmatch(digest):
            raise ValueError("invalid sha256")
        if key in requirements and requirements[key] != role:
            issue("role_mismatch", key, expected=requirements[key], actual=role)
        if role not in rules:
            issue("unknown_role", key, role=role)
        else:
            exp_fmt, versions, magic = rules[role]
            if fmt != exp_fmt or version not in versions:
                issue("format_mismatch", key, expected_format=exp_fmt, allowed_versions=sorted(versions),
                      actual_format=fmt, actual_version=version)
        try:
            file = _asset(root, record.get("path"))
            rel = file.relative_to(root).as_posix().casefold()
            if rel in paths:
                raise ValueError("duplicate/case-colliding path")
            paths.add(rel)
            if size > MAX_BYTES - checked_bytes:
                raise ValueError("total declared size exceeds audit bound")
            if file.stat().st_size != size:
                issue("size_mismatch", key, expected=size, actual=file.stat().st_size)
                continue
            checked_bytes += size
            if role in rules and rules[role][2]:
                with file.open("rb") as f:
                    if f.read(len(rules[role][2])) != rules[role][2]:
                        issue("header_mismatch", key)
            n, got = _digest(file, size)
            if n != size or got != digest:
                issue("integrity_mismatch", key)
        except (OSError, ValueError) as exc:
            issue("asset_unavailable", key, reason=str(exc))
    return {"status": "pass" if not findings else "fail", "returncode": int(bool(findings)),
            "checked_bytes": checked_bytes, "assets": len(assets), "required": len(requirements),
            "findings": findings, "scope": "local manifest/header/hash audit, not semantic parser or gameplay validation"}


def compare_events(reference_path, candidate_path, tolerance_ms=0):
    """Compare ordered, explicitly instrumented semantic events, not frames or assets."""
    _int(tolerance_ms, "tolerance_ms", 0, 60000)
    def read(path):
        d = _obj(_json(path), "trace"); _schema(d)
        scenario = _id(d.get("scenario"), "scenario")
        entries = d.get("events")
        if not isinstance(entries, list) or not entries or len(entries) > 50000:
            raise ValueError("events must be a nonempty bounded list")
        events = []
        seen = set()
        prior = -1
        for e in entries:
            e = _obj(e, "event")
            key = _id(e.get("id"), "event id")
            at = _int(e.get("at_ms"), "event time", 0, 2**53-1)
            value = e.get("value")
            if key in seen or at < prior:
                raise ValueError("duplicate id or nonmonotonic time")
            if type(value) not in (str, int, bool) or (isinstance(value,str) and len(value)>256):
                raise ValueError("event value must be a short string, integer or boolean")
            if type(value) is int and abs(value)>2**53-1:
                raise ValueError("integer value out of range")
            seen.add(key); prior = at
            events.append((key, at, value))
        return scenario, events
    ra, a = read(reference_path); rb, b = read(candidate_path)
    if ra != rb:
        raise ValueError("traces must use the same scenario")
    ma = {e[0]:e for e in a}; mb = {e[0]:e for e in b}
    findings = []
    for key, at, val in a:
        if key not in mb:
            findings.append({"code":"missing_event","id":key})
            continue
        _, bt, bv = mb[key]
        if type(val) is not type(bv) or val != bv:
            findings.append({"code":"value_mismatch","id":key,"expected":val,"actual":bv})
        if abs(bt-at)>tolerance_ms:
            findings.append({"code":"timing_mismatch","id":key,"delta_ms":bt-at})
    for key in sorted(mb.keys()-ma.keys()):
        findings.append({"code":"unexpected_event","id":key})
    if [e[0] for e in a if e[0] in mb] != [e[0] for e in b if e[0] in ma]:
        findings.append({"code":"event_order_mismatch"})
    return {"status":"pass" if not findings else "fail","returncode":int(bool(findings)),
            "scenario":ra,"reference_events":len(a),"candidate_events":len(b),
            "findings":findings,"scope":"instrumented event parity only; not gameplay certification"}
