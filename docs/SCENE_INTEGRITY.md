# Scene integrity and parity toolkit

Portable, original MIT components for existing native 3DS ports and homebrew.
A missing floor, absent collision, stuck transition, missing audio cue or event
regression must not be treated as a mere rendering-quality problem. Separate
pack compatibility, loading order, lifetime, and reference behavior.

## 1. Reject incompatible or partial asset packs before gameplay

```sh
python -m pocketport pack-audit engine-contract.json pack-manifest.json /private/converted
```

The packer writes the manifest **after conversion succeeds**. The engine owns
the contract independently (generate it from its supported parser ABI and
required region/scene asset IDs). Never generate the engine contract from the
candidate pack; that would accept the very omissions it is meant to detect.

Engine contract, JSON schema 1:

```json
{"schema":1,"pack_abi":"engine-v2","formats":{
  "collision":{"format":"grid","versions":[2],"magic_hex":"434c3032"},
  "geometry":{"format":"mesh","versions":[1]},
  "music":{"format":"stream","versions":[1]}
},"required":{"room.floor":"collision","room.mesh":"geometry","room.music":"music"}}
```

Pack manifest: `{"schema":1,"pack_abi":"engine-v2","assets":{...}}`.
Each asset ID maps to a record with relative `path`, `role`, `format`, integer
`version`, exact positive byte `size` and lowercase SHA-256. IDs and roles are
stable identifiers, not display names. Header magic is optional, at byte zero,
and comes from the engine contract; only real parser validation can determine
semantic correctness. Assets use unique paths; split large worlds into
per-region manifests. Required IDs can cover collision, camera, events,
animation, audio, navigation or any engine-defined role. The auditor checks
local files only and returns machine-readable findings and nonzero exit status.
It rejects traversal, symlinks and case-colliding paths. Limits: 4 MiB JSON,
32,768 assets and 16 GiB of checked payloads per audit. Run on a quiescent
staging directory; do not concurrently modify inputs or audit untrusted mounts.

Before distributing a new app build, audit a freshly converted pack and any
explicitly supported older pack. Show an actionable error rather than allowing
play with missing critical data. Repack or migrate only in a separate staging
folder, and retain existing player saves. This audit does not authenticate an
untrusted manifest or parse game-specific data.

## 2. Keep streaming failures from breaking gameplay

Compile `runtime/core/pp_scene_gate.c` and include `pp_scene_gate.h`.
Each required resource group uses one distinct bit (maximum 64 groups).
Define the actual required groups for the target scene. The runtime still
owns loading, memory budgets, leases, worker queues and GPU/DSP fences.

```c
PPSceneGate gate;
uint64_t epoch;
pp_scene_init(&gate, current_scene_id);
enum { COLLISION = 1, WORLD = 2, EVENTS = 4 };
pp_scene_begin(&gate, next_scene_id, COLLISION | WORLD | EVENTS, &epoch);
/* Queue critical groups first; each completion carries its original epoch.
 * Only mark success after parser/version checks and required allocations. */
pp_scene_complete(&gate, epoch, COLLISION, 1);
pp_scene_complete(&gate, epoch, WORLD, 1);
pp_scene_complete(&gate, epoch, EVENTS, 1);
/* At the frame boundary, after the actual old consumer fences have signaled: */
if (pp_scene_commit(&gate, epoch, old_consumers_idle)) {
    /* Activate staged resources atomically on the owner thread, then
       retire old leases. Never publish staged data before this point. */
}
```

The gate tracks one pending generation and retains the current active scene.
Stale completions do not advance it; a failed group blocks commit until a new
generation. Cancellation invalidates pending work. Serialize access on the
owner thread; workers should post messages carrying epoch and resource group.
Discard/release stale results using the engine's ownership rules. The helper
does not allocate, perform I/O, wait, provide thread safety or issue fences.
Do not mark groups ready merely because a read finished. For adjacent sectors,
clamp progression to loaded collision or use a bounded loading transition;
never let visual culling disable physics. Do not block the audio callback.
Use pp_world_plan, pp_plan_stream, pp_cache and residency-budget for separate
memory, prefetch and ownership planning. Measure SD latency by group, keep
critical geometry and collision resident, and defer cosmetic work first.

## 3. Diagnose missing cues and behavioral regressions

```sh
python -m pocketport scene-compare reference.json candidate.json --tolerance-ms 25
```

Both traces are schema-1 JSON, with matching scenario IDs and ordered events:
```json
{"schema":1,"scenario":"room-transition","events":[
  {"id":"entry.1","at_ms":0,"value":true},
  {"id":"audio.start.1","at_ms":100,"value":"cue-a"},
  {"id":"animation.finish.1","at_ms":500,"value":true},
  {"id":"door.unlock.1","at_ms":510,"value":true}
]}
```

Use stable occurrence-specific IDs, monotonic milliseconds relative to the same
scenario start, and explicit string/integer/boolean state values. Log actual
engine events (audio actually starts, animation state, collision contact,
script flag, inventory transaction), not merely requests. Run the same input
sequence, starting state and settings on a lawful reference and the candidate.
The comparison flags missing, extra, mistimed, reordered and changed events.
It does not capture telemetry itself, infer game-specific fixes or measure audio
quality. Use separate traces for different timing/ordering policies; never
weaken correctness checks to manufacture a passing result.

## Reproduce the original fixture

```sh
python examples/scene-integrity/generate.py /tmp/ppa-scene
python -m pocketport pack-audit /tmp/ppa-scene/contract.json /tmp/ppa-scene/manifest.json /tmp/ppa-scene
python -m pocketport scene-compare /tmp/ppa-scene/reference.json /tmp/ppa-scene/candidate.json --tolerance-ms 25
python -m unittest discover -s tests -p test_scene_integrity.py -v
```

The original fixture contains no external game assets or game-specific code.
The portable gate also participates in the existing native performance
benchmark and its automated emulator marker. Physical console behavior and
integration into any third-party engine require independent validation.
