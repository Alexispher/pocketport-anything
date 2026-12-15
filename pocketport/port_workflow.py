"""Read-only port investigation, immutable attempt notes, and evidence readiness gates.

A complete packet is not independent proof of gameplay. No game, external
converter, build script, or emulator is executed by these functions.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from .aaa import detect_engine, research_game
from .field_lab import (CORE_SCENARIOS, analyze_frames, audit_field_manifest,
                        _regular_file, _relative_file, _no_duplicate_json_keys)
from .frontier import PLATFORMS, probe, route
from .image_map import image_map

_ID=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z")
MAX_NOTE_BYTES=65536
MAX_NOTES=2048

def _digest(p):
    digest=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            digest.update(b)
    return digest.hexdigest()

def _json(path,limit=MAX_NOTE_BYTES):
    p=_regular_file(Path(path),limit)
    return json.loads(p.read_text(encoding="utf-8"),object_pairs_hook=_no_duplicate_json_keys)

def _directory_summary(root, max_files):
    counts={}
    scanned=visited=0
    source_markers=[]
    for current,dirs,names in os.walk(root,followlinks=False):
        visited+=1
        if visited>max_files: raise ValueError("Directory budget exceeded")
        dirs[:]=sorted(x for x in dirs if x not in (".git","__pycache__",".venv","node_modules") and not (Path(current)/x).is_symlink())
        for n in sorted(names):
            p=Path(current)/n
            if p.is_symlink() or not p.is_file(): continue
            scanned+=1
            if scanned>max_files: raise ValueError("File budget exceeded")
            suffix=p.suffix.lower()
            k={".c":"native-source",".cpp":"native-source",".cc":"native-source",".h":"native-header",
               ".cs":"managed-source",".java":"managed-source",".class":"java-bytecode",
               ".dll":"library",".exe":"executable",".elf":"executable",".dol":"executable",
               ".3dsx":"executable",".nso":"executable",".nro":"executable",".xbe":"executable",
               ".xex":"executable",".pbp":"container",".rpf":"archive",".bsa":"archive",
               ".pak":"archive",".utoc":"archive",".obj":"mesh",".gltf":"mesh",".glb":"mesh",
               ".png":"image",".dds":"image",".wav":"audio",".ogg":"audio"}.get(suffix,"other")
            counts[k]=counts.get(k,0)+1
            if n.lower() in ("cmakelists.txt","makefile","meson.build","license","copying"):
                if len(source_markers)<64: source_markers.append(p.relative_to(root).as_posix())
    return {"scanned_files":scanned,"file_categories":counts,"build_license_name_candidates":source_markers}

def investigate(path, target, source="auto", game=None, max_files=5000):
    p=Path(path)
    if p.is_symlink() or target not in PLATFORMS or (source!="auto" and source not in PLATFORMS):
        raise ValueError("Expected regular input and known platform IDs")
    if type(max_files) is not int or not 1<=max_files<=10000: raise ValueError("Invalid file limit")
    result={"schema_version":1,"target":target,"source":source,"status":"investigation-only",
            "risk":"unassessed","permission_status":"operator must verify authorized input and licensing",
            "missing_evidence":["exact game revision","license and permission","measured destination memory and GPU budgets","native build and reference gameplay"]}
    tasks=[]
    def task(id,command,acceptance):
        tasks.append({"id":id,"argv":command,"acceptance":acceptance})
    if p.is_file():
        observed=probe(p)
        result["file_probe"]=observed
        result["input_sha256"]=_digest(p)
        candidates=observed["platform_candidates"]
        if source=="auto" and len(candidates)==1: result["source"]=candidates[0]
        if source!="auto" and candidates and source not in candidates:
            result["source_conflict"]="Declared source differs from header candidates; resolve before adapting"
        try:
            result["image_map"]=image_map(p)
        except ValueError as exc:
            result["image_map_unavailable"]=str(exc)
        task("verify-input",["pocketport","frontier-probe",str(p)],"Confirm exact title, build, source platform and file provenance")
        if "image_map" in result:
            task("map-executable",["pocketport","image-map",str(p)],"Review ISA, address ranges, code and unsupported relocations before extraction")
        result["risk"]="high: binary runtime and platform services require adaptation"
    elif p.is_dir():
        summary=_directory_summary(p,max_files)
        result["directory_summary"]=summary
        result["engine_evidence"]=detect_engine(p,max_files=max_files)
        task("detect-engine",["pocketport","detect-engine",str(p)],"Review bounded engine evidence, no engine match is a compatibility verdict")
        has_native=summary["file_categories"].get("native-source",0)>0
        if has_native and target in ("old3ds","new3ds"):
            task("audit-source",["pocketport","source-audit",str(p),"--target",target],"Review licenses, dependency and rendering blockers")
            result["risk"]="unmeasured: native source candidates present"
        else:
            result["risk"]="high: engine/source and runtime availability unverified"
    else: raise ValueError("Input does not exist")
    if result["source"]!="auto":
        result["route_research"]=route(result["source"],target,has_source=bool(
            result.get("directory_summary",{}).get("file_categories",{}).get("native-source",0)))
        task("compare-platforms",["pocketport","frontier-route",result["source"],target],
             "Review architecture, ABI, graphics and service adaptation")
    if game:
        result["catalogue"]=research_game(game)
        task("research-title",["pocketport","research",game],"Review source candidates and exact revision")
    task("check-environment",["pocketport","doctor"],"Identify actual installed build and media tools; destination SDK must be independently verified")
    result["tasks"]=tasks
    result["next_stage"]="Choose a reviewed route; isolate authorized assets, implement native vertical slice, build, collect evidence and test."
    result["scope"]="Read-only local triage. argv arrays are proposed commands, not executed; no automatic build or game compatibility."
    return result

def _journal_root(path,create=False):
    p=Path(path)
    if p.is_symlink(): raise ValueError("Symlink journal root")
    if create: p.mkdir(parents=False,exist_ok=True)
    if not p.is_dir(): raise ValueError("Expected journal directory")
    return p

def record_attempt(journal, attempt_id, stage, outcome, summary, evidence=None):
    if not _ID.fullmatch(attempt_id) or stage not in ("investigate","adapt","build","emulator","hardware","regression") or outcome not in ("pass","fail","blocked","partial","untested"):
        raise ValueError("Invalid attempt ID, stage or outcome")
    if not isinstance(summary,str) or not 1<=len(summary)<=4096 or not summary.strip():
        raise ValueError("Attempt needs bounded nonempty summary")
    root=_journal_root(journal,create=True)
    entry={"schema_version":1,"id":attempt_id,"stage":stage,"reported_outcome":outcome,"summary":summary,
           "independently_verified":False}
    if evidence is not None:
        p=_regular_file(Path(evidence),128*1024*1024)
        entry["evidence"]={"filename":p.name,"sha256":_digest(p),"bytes":p.stat().st_size}
    with (root/(attempt_id+".json")).open("x",encoding="utf-8") as f:
        json.dump(entry,f,sort_keys=True,indent=2); f.write("\n")
    return entry

def project_status(journal):
    root=_journal_root(journal)
    attempts=[]
    for p in sorted(root.iterdir()):
        if p.suffix!=".json": continue
        if len(attempts)>=MAX_NOTES: raise ValueError("Attempt journal exceeds bound")
        x=_json(p)
        if not isinstance(x,dict) or x.get("id")!=p.stem or x.get("schema_version")!=1 or x.get("independently_verified") is not False:
            raise ValueError("Invalid attempt entry")
        attempts.append(x)
    return {"schema_version":1,"status":"operator-reported-history","attempts":attempts,
            "note":"Each attempt has an explicit unique ID; prior attempts remain unchanged. Evidence hashes are recorded, not independently observed."}

def proof_gate(path):
    """Require separate same-build emulator/hardware packets before review.

    This checks integrity and presence, not whether the operator captured real
    gameplay or whether comparison artifacts demonstrate equivalence.
    """
    p=Path(path)
    data=_json(p)
    if not isinstance(data,dict) or data.get("schema_version")!=1 or not isinstance(data.get("runs"),list) or len(data["runs"])>2:
        raise ValueError("Expected gate schema_version 1 with up to two runs")
    problems=[]
    runs=[]
    hashes=set()
    targets=set()
    seen=set()
    for run in data["runs"]:
        if not isinstance(run,dict) or set(run)!={"environment","field_manifest","telemetry","screenshot","reference_comparison","crash_log"}:
            raise ValueError("Invalid gate run schema")
        env=run["environment"]
        if env not in ("emulator","hardware") or env in seen: raise ValueError("Duplicate or invalid environment")
        seen.add(env)
        field_path=_relative_file(p.parent,run["field_manifest"],65536)
        audit=audit_field_manifest(field_path)
        raw=_json(field_path)
        targets.add(audit["target"])
        if audit["actual_artifact_sha256"]: hashes.add(audit["actual_artifact_sha256"])
        if not audit["artifact_header_and_sha256_verified"] or audit["issues"]:
            problems.append(env+": native artifact or scenario integrity incomplete")
        if audit["artifact_header_and_sha256_verified"]:
            binary=_relative_file(field_path.parent,raw["artifact"]["path"],128*1024*1024)
            try:
                if image_map(binary)["format"]!="3DSX": raise ValueError("Not a mapped 3DSX")
            except ValueError:
                problems.append(env+": invalid structural 3DSX map")
        completed={s["id"] for s in audit["recorded_scenarios"] if s["environment"]==env
                   and s["reported_result"]=="pass" and s["same_build_hash"] and s["evidence_file_present"]}
        missing=sorted(set(CORE_SCENARIOS)-completed)
        if missing: problems.append(env+": missing scenario evidence: "+", ".join(missing))
        metrics=analyze_frames(_relative_file(p.parent,run["telemetry"],4*1024*1024))
        if metrics["source_rows"]<30: problems.append(env+": fewer than 30 sampled frames")
        if set(metrics["minimum_available_kb"])!={"heap_free_kb","linear_free_kb","vram_free_kb"}:
            problems.append(env+": incomplete memory telemetry")
        files={}
        for kind in ("screenshot","reference_comparison","crash_log","telemetry"):
            artifact=_relative_file(p.parent,run[kind],128*1024*1024)
            if not artifact.stat().st_size: problems.append(env+": empty "+kind)
            if kind=="screenshot":
                with artifact.open("rb") as f: signature=f.read(8)
                if signature!=b"\x89PNG\r\n\x1a\n": problems.append(env+": screenshot is not PNG")
            files[kind]={"sha256":_digest(artifact),"bytes":artifact.stat().st_size}
        runs.append({"environment":env,"target":audit["target"],"missing_scenarios":missing,"telemetry":metrics,"files":files})
    for env in ("emulator","hardware"):
        if env not in seen: problems.append("Missing "+env+" run")
    if len(hashes)!=1 or len(targets)!=1: problems.append("Runs must identify the same native binary hash and target")
    return {"schema_version":1,"status":"blocked" if problems else "ready-for-independent-review",
            "returncode":1 if problems else 0,
            "issues":problems,"runs":runs,"artifact_sha256":next(iter(hashes)) if len(hashes)==1 else None,
            "playable_verified":False,"scope":"Integrity and evidence completeness only. Independent gameplay review is mandatory."}
