"""Read-only per-frame bottleneck triage and matched-workload comparisons.

Thresholds are explicit heuristics, not proof of causation. CPU/GPU timings
may overlap; never add them to infer frame duration.
"""
from __future__ import annotations
import csv
import math
from pathlib import Path
from statistics import mean
from .field_lab import _regular_file, _percentile, MAX_CSV_BYTES, MAX_FRAMES

TIME_FIELDS=("cpu_ms","gpu_ms","stream_ms","logic_ms","render_submit_ms","animation_ms",
             "collision_ms","audio_ms","wait_ms","script_ms","decode_ms")
COUNT_FIELDS=("draw_calls","triangles","sd_read_kb","audio_underruns","cache_misses","hle_calls",
              "heap_free_kb","linear_free_kb","vram_free_kb","simulation_debt_ticks")
MEMORY_FIELDS=("heap_free_kb","linear_free_kb","vram_free_kb")
EXPERIMENTS={
 "cpu_ms":"Profile hot functions, HLE calls, interpreted scripts and allocation; compare simulation ticks.",
 "gpu_ms":"Measure opaque/transparent passes independently; test order-safe batching, visibility and overdraw.",
 "stream_ms":"Trace SD latency, cache misses and transition prefetch; preserve required collision/audio resources.",
 "logic_ms":"Profile state machines and entity updates; specialize verified hot logic, preserve event ordering.",
 "render_submit_ms":"Measure vertex conversion and GPU state changes; test immutable buffers and adjacent batching.",
 "animation_ms":"Measure skinning and animation separately; test presentation-only distance LOD, preserve hitboxes.",
 "collision_ms":"Measure broad-phase candidates and narrow-phase time; preserve contact behavior.",
 "audio_ms":"Measure audio callbacks, decode cost and buffer underruns; test prefetch and worker scheduling.",
 "wait_ms":"Distinguish GPU fences, vsync, locks and I/O waits before changing thread scheduling.",
 "script_ms":"Measure interpreter dispatch and HLE boundaries; specialize only verified operations.",
 "decode_ms":"Move repeatable asset decoding offline using pinned conversion recipes."
}
def _load(path):
    p=_regular_file(Path(path),MAX_CSV_BYTES)
    out=[]
    with p.open(encoding="utf-8-sig",newline="") as f:
        rows=csv.DictReader(f)
        if not rows.fieldnames or "frame_ms" not in rows.fieldnames or len(rows.fieldnames)>64 or len(set(rows.fieldnames))!=len(rows.fieldnames):
            raise ValueError("Expected unique columns including frame_ms")
        for i,row in enumerate(rows,1):
            if i>MAX_FRAMES or None in row or any(v is None for v in row.values()):
                raise ValueError("Invalid or excessive telemetry rows")
            phase=row.get("phase") or "unspecified"
            if len(phase)>64 or not phase.isprintable(): raise ValueError("Invalid phase")
            x={"phase":phase}
            for key in ("frame_ms",*TIME_FIELDS,*COUNT_FIELDS):
                v=row.get(key)
                if v in (None,""): continue
                n=float(v)
                if not math.isfinite(n) or n<0 or n>1e12 or (key=="frame_ms" and n<=0):
                    raise ValueError("Invalid telemetry value: "+key)
                x[key]=n
            if "frame_ms" not in x: raise ValueError("Missing frame_ms")
            out.append(x)
    if not out: raise ValueError("Empty telemetry")
    return out

def _correlation(x,y):
    a,b=mean(x),mean(y)
    xx=sum((v-a)**2 for v in x); yy=sum((v-b)**2 for v in y)
    if not xx or not yy: return None
    return round(max(-1,min(1,sum((u-a)*(v-b) for u,v in zip(x,y))/math.sqrt(xx*yy))),3)

def _phase(rows,budget,reserve):
    frames=[r["frame_ms"] for r in rows]
    late=[r for r in rows if r["frame_ms"]>budget]
    findings=[]
    for key in TIME_FIELDS:
        paired=[(r["frame_ms"],r[key]) for r in rows if key in r]
        if not paired: continue
        slow=[r[key] for r in late if key in r]
        coverage=len(paired)/len(rows)
        corr=_correlation(*zip(*paired)) if len(paired)>=10 else None
        p95=_percentile([v for _,v in paired],.95)
        # Avoid declaring a culprit based on sparse samples or a single outlier.
        if len(paired)>=10 and coverage>=.8 and len(slow)>=3 and (mean(slow)>=budget*.5 or (corr is not None and corr>=.65 and p95>=budget*.2)):
            findings.append({"metric":key,"kind":"timing-candidate","p95_ms":p95,
                             "late_frame_mean_ms":round(mean(slow),3),"correlation":corr,
                             "coverage":round(coverage,3),"next_experiment":EXPERIMENTS[key]})
    findings.sort(key=lambda x:(-x["late_frame_mean_ms"],x["metric"]))
    memory={}
    for key in MEMORY_FIELDS:
        v=[r[key] for r in rows if key in r]
        if v:
            memory[key]={"min_kb":min(v),"samples":len(v)}
            if key in reserve and min(v)<reserve[key]:
                findings.append({"metric":key,"kind":"below-declared-reserve","minimum_kb":min(v),
                                 "reserve_kb":reserve[key],"next_experiment":"Measure allocation peak and lifetime; reduce resident resources without removing gameplay state."})
    for key,experiment in (("audio_underruns","Check audio buffering and decode deadlines; do not assume a sample-rate bug."),
                           ("simulation_debt_ticks","Measure simulation backlog; do not discard ticks to inflate FPS.")):
        v=[r[key] for r in rows if key in r]
        if v and max(v)>0:
            findings.append({"metric":key,"kind":"observed-nonzero","maximum":max(v),"next_experiment":experiment})
    return {"samples":len(rows),"mean_ms":round(mean(frames),3),"p95_ms":_percentile(frames,.95),
            "p99_ms":_percentile(frames,.99),"over_budget":len(late),"memory":memory,"findings":findings,
            "missing_metrics":[key for key in (*TIME_FIELDS,*MEMORY_FIELDS) if not any(key in r for r in rows)]}

def diagnose(path, fps=30, reserve=None):
    if type(fps) is not int or fps not in (20,30,60): raise ValueError("FPS target must be 20, 30 or 60")
    reserve={} if reserve is None else reserve
    if not isinstance(reserve,dict) or any(k not in MEMORY_FIELDS or type(v) not in (int,float) or not math.isfinite(v) or v<0 for k,v in reserve.items()):
        raise ValueError("Invalid declared memory reserves")
    rows=_load(path); phases={}
    for row in rows: phases.setdefault(row["phase"],[]).append(row)
    return {"status":"telemetry-triage","target_fps":fps,"frame_budget_ms":round(1000/fps,3),
            "phases":{k:_phase(v,1000/fps,reserve) for k,v in sorted(phases.items())},
            "note":"Candidates are heuristic, not causal proof. Timings can overlap. Missing measurements are unknown."}

def compare(before,after,fps=30):
    a,b=diagnose(before,fps),diagnose(after,fps)
    if set(a["phases"])!=set(b["phases"]): raise ValueError("Phase labels differ; capture matching workloads")
    result={}
    for key in a["phases"]:
        x,y=a["phases"][key],b["phases"][key]
        if min(x["samples"],y["samples"])<30: raise ValueError("Require at least 30 samples per matching phase")
        result[key]={"before_samples":x["samples"],"after_samples":y["samples"],
                     "p95_before_ms":x["p95_ms"],"p95_after_ms":y["p95_ms"],
                     "p95_delta_ms":round(y["p95_ms"]-x["p95_ms"],3),
                     "mean_delta_ms":round(y["mean_ms"]-x["mean_ms"],3),
                     "late_fraction_delta":round(y["over_budget"]/y["samples"]-x["over_budget"]/x["samples"],4),
                     "memory_min_delta_kb":{k:y["memory"][k]["min_kb"]-x["memory"][k]["min_kb"] for k in x["memory"].keys() & y["memory"].keys()}}
    return {"status":"comparison-needs-workload-review","phases":result,"gameplay_equivalence_verified":False,
            "note":"Same labels are not proof of identical workloads; record device, builds, settings, route and gameplay independently."}
