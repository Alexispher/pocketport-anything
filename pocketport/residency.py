"""Explicit scene and transition memory budget analysis; no model-based guesses."""
from __future__ import annotations
from pathlib import Path
from .resource_pack import _json_file

POOLS = ("heap", "linear", "vram")
MAX_BYTES = 0xffffffff


def _amounts(value):
    if not isinstance(value, dict) or set(value) != set(POOLS):
        raise ValueError("Expected heap, linear and vram byte counts")
    if any(type(v) is not int or not 0 <= v <= MAX_BYTES for v in value.values()):
        raise ValueError("Byte counts must be nonnegative uint32 integers")
    return value


def analyze_residency(path: Path) -> dict:
    data = _json_file(Path(path))
    keys = {"target", "budget", "base", "application_bytes", "resources", "scenes", "transitions"}
    if not isinstance(data, dict) or set(data) != keys or data["target"] not in ("old3ds", "new3ds"):
        raise ValueError("Invalid residency manifest; see resource pipeline documentation")
    budget, base = _amounts(data["budget"]), _amounts(data["base"])
    app = data["application_bytes"]
    if type(app) is not int or not 0 < app <= MAX_BYTES:
        raise ValueError("Explicit application_bytes is required")
    resources, scenes, transitions = data["resources"], data["scenes"], data["transitions"]
    if not isinstance(resources, dict) or not 1 <= len(resources) <= 4096:
        raise ValueError("Expected 1..4096 resource records")
    if not isinstance(scenes, dict) or not 1 <= len(scenes) <= 256:
        raise ValueError("Expected 1..256 named scenes")
    if not isinstance(transitions, list) or len(transitions) > 1024:
        raise ValueError("Expected at most 1024 transitions")
    for name, values in resources.items():
        if not name or len(name) > 128:
            raise ValueError("Invalid resource name")
        _amounts(values)
    sets = {}
    for name, ids in scenes.items():
        if not name or len(name) > 128 or not isinstance(ids, list) or len(ids) > 4096:
            raise ValueError("Invalid scene")
        if any(not isinstance(r, str) or r not in resources for r in ids):
            raise ValueError("Scene references unknown resource")
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate resource in scene")
        sets[name] = set(ids)

    def measure(ids):
        used = {p: base[p] + sum(resources[r][p] for r in ids) for p in POOLS}
        headroom = {p: budget[p] - used[p] for p in POOLS}
        headroom["application"] = app - used["heap"] - used["linear"]
        return {"used_bytes": used, "headroom_bytes": headroom,
                "fits_declared_budget": min(headroom.values()) >= 0}

    results = {name: measure(ids) for name, ids in sorted(sets.items())}
    overlaps = []
    for pair in transitions:
        if not isinstance(pair, list) or len(pair) != 2 or any(not isinstance(s, str) or s not in sets for s in pair):
            raise ValueError("Transition must name two existing scenes")
        a, b = pair
        overlaps.append({"from": a, "to": b, **measure(sets[a] | sets[b])})
    return {"target": data["target"], "status": "declared-residency-analyzed", "scenes": results,
            "transitions": overlaps, "all_fit": all(r["fits_declared_budget"] for r in [*results.values(), *overlaps]),
            "note": "Estimates from supplied byte counts; not a live memory measurement. Include staging, fragmentation, render targets and audio in base or resources."}
