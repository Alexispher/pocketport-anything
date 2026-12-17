"""Bounded, read-only analysis of instrumented gameplay sessions."""
from __future__ import annotations

import csv
import math
from pathlib import Path
from statistics import median
from .field_lab import _regular_file, _percentile, MAX_CSV_BYTES, MAX_FRAMES

MEMORY = ("heap_free_kb", "linear_free_kb", "vram_free_kb")
STAGES = ("effect_ms", "entity_ms", "gpu_ms", "wait_ms", "stream_ms")
OPTIONAL = (*MEMORY, *STAGES, "entity_count", "render_scale")
EVENTS = {"suspend_request": "suspend_ready", "resume_request": "resume_ready"}
KINDS = {"frame", *EVENTS, *EVENTS.values()}
REQUIRED = {"kind", "at_ms", "phase", "cycle", "frame_ms"}


def _number(raw, name, positive=False):
    try:
        n = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid " + name) from exc
    if not math.isfinite(n) or not 0 <= n <= 1e12 or (positive and n == 0):
        raise ValueError("Out-of-range " + name)
    return n


def analyze_session(path, fps=30, lifecycle_budget_ms=1000):
    """Report candidates, not causes; no capture, execution, or auto-fixes."""
    if type(fps) is not int or fps not in (20, 30, 60):
        raise ValueError("Invalid FPS target")
    if type(lifecycle_budget_ms) not in (int, float):
        raise ValueError("Invalid lifecycle budget")
    lifecycle_budget_ms = _number(lifecycle_budget_ms, "lifecycle budget", True)
    path = _regular_file(Path(path), MAX_CSV_BYTES)
    groups = {}
    pending = None
    intervals = []
    incomplete = []
    previous_time = -1
    previous_cycle = -1
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames or []
        if len(names) > 64 or len(names) != len(set(names)) or not REQUIRED <= set(names):
            raise ValueError("Invalid session CSV header")
        for i, row in enumerate(reader, 1):
            if i > MAX_FRAMES or None in row or any(v is None for v in row.values()):
                raise ValueError("Invalid or excessive session rows")
            kind = row["kind"]
            if kind not in KINDS:
                raise ValueError("Unknown session event")
            now = _number(row["at_ms"], "at_ms")
            if now < previous_time:
                raise ValueError("Session clock must be monotonic")
            previous_time = now
            if kind != "frame":
                if any(row.get(k) for k in ("phase", "cycle", "frame_ms", *OPTIONAL)):
                    raise ValueError("Event rows cannot contain frame metrics")
                if kind in EVENTS:
                    if pending:
                        incomplete.append({"event": pending[0], "at_ms": pending[1]})
                    pending = (kind, now)
                elif pending and EVENTS[pending[0]] == kind:
                    duration = now - pending[1]
                    intervals.append({"event": pending[0], "duration_ms": round(duration, 3),
                                      "over_budget": duration > lifecycle_budget_ms})
                    pending = None
                else:
                    incomplete.append({"event": kind, "at_ms": now})
                continue
            phase = row["phase"]
            if not phase or len(phase) > 64 or not phase.isprintable():
                raise ValueError("Invalid phase")
            cycle = _number(row["cycle"], "cycle")
            if not cycle.is_integer() or cycle < previous_cycle or cycle > 1000000:
                raise ValueError("Cycle must be a nondecreasing integer")
            previous_cycle = cycle
            values = {"frame_ms": _number(row["frame_ms"], "frame_ms", True)}
            for key in OPTIONAL:
                if row.get(key) not in (None, ""):
                    values[key] = _number(row[key], key, key == "render_scale")
            groups.setdefault(phase, {}).setdefault(int(cycle), []).append(values)
    if pending:
        incomplete.append({"event": pending[0], "at_ms": pending[1]})
    if not groups:
        raise ValueError("No frame observations")
    budget = 1000 / fps
    phases = {}
    for phase, cycles in sorted(groups.items()):
        summaries = []
        for cycle, frames in sorted(cycles.items()):
            metrics = {}
            for key in OPTIONAL:
                observed = [r[key] for r in frames if key in r]
                if observed:
                    metrics[key] = {"samples": len(observed), "median": round(median(observed), 3),
                                    "min": min(observed), "max": max(observed),
                                    "p95": _percentile(observed, .95)}
            late = [r for r in frames if r["frame_ms"] > budget]
            candidates = []
            for key in STAGES:
                measured = [r[key] for r in late if key in r]
                if len(frames) >= 30 and len(measured) >= 3 and len(measured) >= .8 * len(late) and metrics[key]["samples"] >= .8 * len(frames) and median(measured) >= budget / 2:
                    candidates.append(key)
            summaries.append({"cycle": cycle, "samples": len(frames),
                              "frame_p95_ms": _percentile([r["frame_ms"] for r in frames], .95),
                              "late_frames": len(late), "metrics": metrics,
                              "timing_candidates": candidates})
        trends = []
        # Do not skip under-sampled cycles to manufacture a monotonic trend.
        if len(summaries) >= 3 and all(s["samples"] >= 30 for s in summaries):
            times = [s["frame_p95_ms"] for s in summaries]
            if all(a <= b for a, b in zip(times, times[1:])) and times[-1] - times[0] >= max(5, times[0] * .2):
                trends.append({"kind": "progressive-frame-time", "first_ms": times[0], "last_ms": times[-1]})
            for key in MEMORY:
                if all(s["metrics"].get(key, {}).get("samples", 0) >= .8 * s["samples"] for s in summaries):
                    vals = [s["metrics"][key]["median"] for s in summaries]
                    if all(a >= b for a, b in zip(vals, vals[1:])) and vals[0] - vals[-1] >= max(256, vals[0] * .1):
                        trends.append({"kind": "declining-free-memory", "metric": key,
                                       "first_kb": vals[0], "last_kb": vals[-1]})
        phases[phase] = {"cycles": summaries, "trends": trends}
    return {"status": "session-triage", "target_fps": fps, "phases": phases,
            "lifecycle_budget_ms": lifecycle_budget_ms, "lifecycle_intervals": intervals,
            "unpaired_events": incomplete, "gameplay_equivalence_verified": False,
            "note": "Heuristics only. Match scene, input, build, hardware and settings across cycles. Missing metrics are unknown; sleep time is not measured as a stall."}
