"""Deterministic, bounded resource packs for PC conversion and native streaming."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import zlib

MAGIC = b"PPPACK1\0"
HEADER = struct.Struct("<8sI")
ENTRY = struct.Struct("<IIII32s")  # id, offset, size, CRC32, SHA256
MAX_ENTRIES = 4096
MAX_ASSET = 32 * 1024 * 1024
MAX_PACK = 0x7fffffff
BLOCK = 65536


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def _json_file(path: Path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
        raise ValueError("Expected a regular JSON manifest at most 1 MiB")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)


def _source(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative or "\0" in relative:
        raise ValueError("Expected a safe POSIX relative resource path")
    parts = relative.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise ValueError("Unsafe resource path")
    candidate = root
    for part in parts:
        candidate = candidate / part
        if candidate.is_symlink():
            raise ValueError("Symlinked resource path")
    if not candidate.is_file() or not candidate.resolve().is_relative_to(root):
        raise ValueError("Resource must be a local regular file")
    return candidate


def _digest(stream, size: int, output=None):
    digest = hashlib.sha256()
    crc = 0
    remaining = size
    while remaining:
        block = stream.read(min(remaining, BLOCK))
        if not block:
            raise ValueError("Truncated resource")
        digest.update(block)
        crc = zlib.crc32(block, crc)
        if output is not None:
            output.write(block)
        remaining -= len(block)
    return crc, digest.digest()


def _scan(path: Path, output=None):
    size = path.stat().st_size
    if not 0 < size <= MAX_ASSET:
        raise ValueError("Resource must be 1 byte to 32 MiB; split large assets into chunks")
    with path.open("rb") as stream:
        crc, digest = _digest(stream, size, output)
        if stream.read(1):
            raise ValueError("Resource changed during read")
    return size, crc, digest


def build_pack(manifest: Path, output: Path) -> dict:
    manifest, output = Path(manifest), Path(output)
    data = _json_file(manifest)
    if not isinstance(data, dict) or set(data) != {"resources"}:
        raise ValueError("Manifest must contain only resources")
    resources = data["resources"]
    if not isinstance(resources, list) or not 1 <= len(resources) <= MAX_ENTRIES:
        raise ValueError("Expected 1..4096 resources")
    root = manifest.parent.resolve()
    entries, seen = [], set()
    for item in resources:
        if not isinstance(item, dict) or set(item) != {"id", "path"}:
            raise ValueError("Each resource requires id and path")
        rid = item["id"]
        if type(rid) is not int or not 1 <= rid <= 0xffffffff or rid in seen:
            raise ValueError("Resource IDs must be unique nonzero uint32 values")
        seen.add(rid)
        path = _source(root, item["path"])
        entries.append((rid, path, _scan(path)))
    entries.sort(key=lambda x: x[0])
    offset = HEADER.size + ENTRY.size * len(entries)
    unique, index = {}, []
    for rid, path, key in entries:
        size, crc, digest = key
        if key not in unique:
            unique[key] = (offset, path)
            offset += size
            if offset > MAX_PACK:
                raise ValueError("Pack exceeds signed 32-bit seek range")
        index.append((rid, unique[key][0], size, crc, digest))
    # Exclusive creation protects inputs and previous outputs; no partial pack survives errors.
    with output.open("xb") as stream:
        try:
            stream.write(HEADER.pack(MAGIC, len(index)))
            for record in index:
                stream.write(ENTRY.pack(*record))
            for key, (_, path) in unique.items():
                if _scan(path, stream) != key:
                    raise ValueError("Resource changed between scan and pack")
            stream.flush()
            result = verify_pack(output)
        except BaseException:
            stream.close()
            output.unlink()
            raise
    result["status"] = "pack-built-and-verified"
    return result


def verify_pack(path: Path) -> dict:
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular resource pack")
    length = path.stat().st_size
    if not HEADER.size <= length <= MAX_PACK:
        raise ValueError("Invalid pack size")
    with path.open("rb") as stream:
        magic, count = HEADER.unpack(stream.read(HEADER.size))
        start = HEADER.size + ENTRY.size * count
        if magic != MAGIC or not 1 <= count <= MAX_ENTRIES or start > length:
            raise ValueError("Invalid resource pack header")
        segments, previous = {}, 0
        logical_bytes = 0
        for _ in range(count):
            rid, offset, size, crc, digest = ENTRY.unpack(stream.read(ENTRY.size))
            if rid <= previous or not 0 < size <= MAX_ASSET or offset < start or offset + size > length:
                raise ValueError("Invalid resource index")
            previous = rid
            logical_bytes += size
            entry = (size, crc, digest)
            if offset in segments and segments[offset] != entry:
                raise ValueError("Conflicting shared resource offset")
            segments[offset] = entry
        cursor = start
        for offset, (size, crc, digest) in sorted(segments.items()):
            if offset != cursor:
                raise ValueError("Overlapping resource ranges or gaps")
            stream.seek(offset)
            if _digest(stream, size) != (crc, digest):
                raise ValueError("Resource checksum mismatch")
            cursor += size
        if cursor != length:
            raise ValueError("Unexpected trailing data")
    return {"status": "pack-verified", "resources": count, "unique_payloads": len(segments),
            "pack_bytes": length, "deduplicated_bytes": logical_bytes - (length - start),
            "note": "Host integrity verification only; asset formats and gameplay are not validated."}
