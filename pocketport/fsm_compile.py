"""Compile a small explicit state/event table to C99 dispatch.

This is a portable dispatch layer, not a PlayMaker/Lua/managed-code parser.
Actions are caller-implemented integer IDs. One event per call, no implicit
state chaining. Return -1 for missing transition; state is left unchanged.
"""
import json
import re
from pathlib import Path
from .field_lab import _regular_file, _no_duplicate_json_keys

ID=re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
def compile_fsm(spec):
    if not isinstance(spec,dict) or set(spec)!={"schema_version","states","events","actions","transitions"} or spec["schema_version"]!=1:
        raise ValueError("Invalid FSM schema")
    groups=[]
    for key in ("states","events","actions"):
        names=spec[key]
        if not isinstance(names,list) or not 1<=len(names)<=256 or any(not isinstance(n,str) or not ID.fullmatch(n) for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid "+key)
        groups.append({n:i for i,n in enumerate(names)})
    states,events,actions=groups
    transitions=spec["transitions"]
    if not isinstance(transitions,list) or not 1<=len(transitions)<=16384: raise ValueError("Invalid transition count")
    table={}
    for t in transitions:
        if not isinstance(t,dict) or set(t)!={"state","event","next","action"} or any(not isinstance(v,str) for v in t.values()):
            raise ValueError("Invalid transition")
        if t["state"] not in states or t["next"] not in states or t["event"] not in events or t["action"] not in actions:
            raise ValueError("Unknown transition label")
        key=(states[t["state"]],events[t["event"]])
        if key in table: raise ValueError("Ambiguous transition")
        table[key]=(states[t["next"]],actions[t["action"]])
    lines=["#include <stdint.h>","/* Generated dispatch only; caller executes action ID. */",
           "int pp_fsm_step(uint16_t *state, uint16_t event, uint16_t *action) {",
           f"    if (!state || !action || state==action || *state>={len(states)}u || event>={len(events)}u) return -1;",
           "    switch ((uint32_t)*state * 256u + event) {"]
    for (s,e),(n,a) in sorted(table.items()):
        lines.append(f"    case {s*256+e}u: *state={n}u; *action={a}u; return 0;")
    lines+=["    default: return -1;","    }","}",""]
    return "\n".join(lines),{"states":states,"events":events,"actions":actions,"transitions":len(table)}

def compile_file(source,dest):
    p=_regular_file(Path(source),1024*1024)
    spec=json.loads(p.read_text(encoding="utf-8"),object_pairs_hook=_no_duplicate_json_keys)
    code,metadata=compile_fsm(spec)
    with Path(dest).open("x",encoding="utf-8") as f: f.write(code)
    return {"status":"compiled-explicit-fsm-dispatch",**metadata,
            "scope":"State/event dispatch only. Caller must implement and verify actions and timing."}
