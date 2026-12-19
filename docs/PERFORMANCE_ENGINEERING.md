# PocketPort Performance Engineering

December 15, 2026. This extension is meant for existing native ports as well as new REA-assisted ports. It is original PPA code; no upstream source/assets have been copied. External findings are research leads, not performance claims for PPA.

## Survey and reusable experiments

| Project | Observed or reported obstacle | Next experiment |
| --- | --- | --- |
| [Resident Evil 4 / PuebloCTR](https://github.com/lonelyversemaker/PuebloCTR) | Heavy rain and large fights reduce reported frame rate; native renderer already exists. | Compare opaque/transparent timings, draw-state changes and GPU wait in identical fights. |
| [Hollow Knight / HK3DS](https://github.com/silviognotti/HK3DS/releases) | Release notes include fixes to boss behavior, hitboxes and Old 3DS False Knight arena. Earlier developer report identified slow game logic. | Measure per-room logic and allocation peaks; specialize explicit state dispatch only after reference tests. |
| [Dark Souls / DarkSouls3DS](https://github.com/bukovinianforest/DarkSouls3DS) | Runtime exposes stage timing, chunk and resource residency metrics; no single measured universal bottleneck established. | Collect frame-stage telemetry and prioritize collision-critical resources. |
| [Persona 3 Portable / P3P3DS](https://github.com/endercodezz/P3P3DS) | Maintainer reports early New 3DS gameplay at target rate; Old hardware fails memory requirements; callback and numeric differences remain. | Measure generated code, heap and guest RAM separately; profile HLE dispatch and callback ordering. |
| [Silent Hill 2 / sh23ds](https://github.com/ankushKun/sh23ds/blob/main/port/STATUS.md) | Recent status notes player-reported interaction/state problems and scripted emulator playtests. | Reproduce progression and interaction traces; compare behavior before visual optimization. |
| [GTA III / REGTA](https://github.com/Epic0522/REGTA-3DSPort-Complete) | Maintainer reports busy-scene frame drops and SD-sensitive streaming. | Compare identical routes with SD latency and draw metrics. |
| [GTA Vice City / REGTA](https://github.com/Epic0522/REGTA-3DSPort-Complete) | Maintainer reports demanding scenes can cause frame drops and audio interruptions. | Profile audio underruns and streaming deadlines. |
| [GTA Liberty City Stories / REGTA](https://github.com/Epic0522/REGTA-3DSPort-Complete) | Maintainer reports main story completed on New 3DS; optional activities remain unverified. | Profile world transitions and validate optional gameplay separately. |
| [Morrowind / mw3ds](https://github.com/3ds-conspiracy/mw3ds) | Old profile changes visibility, animation frequency and resource residency; emulator memory checks do not measure hardware frame time. | Measure outdoors/indoors separately; preserve collision and simulation while reducing visual costs. |
| [Ocarina of Time / native 3DS](https://github.com/LopezTutoriales/OOT-64-3DS-Port-ESP/blob/main/docs/3ds-native-speed-research.md) | Project records CPU-side render preparation and state-management optimization experiments. | Measure submission and vertex processing; preserve shader and state semantics. |
| [F-Zero X / G-Diffuser](https://hypnotize.works/gdx-3ds/postmortem/difficulties.html) | Postmortem identifies CPU display-list interpretation as an early bottleneck even when GPU idle. | Separate interpreter cost from GPU time; compare matched race traces. |
| [Sonic Mania / 3DS](https://www.gamebrew.org/wiki/Sonic_Mania_3DS_%28tinaut1986%29) | GPU-rendered adaptation is reported as improving hardware coverage compared with CPU rendering. | Measure software versus hardware rendering and verify visual equivalence. |
| [Stardew Valley / SV3DS](https://github.com/gonzalo-araoz/SV3DS-releases/issues/154) | Public user issue records interaction and setup difficulties; cause is not independently established. | Record exact edition, asset conversion logs and gameplay reproduction. |
| [Gen1Recomp / 3DS](https://github.com/cohako/gen1recomp-lua-native-3ds-port) | Maintainer identifies interpreted Lua as the frame-time cost while GPU is mostly idle. | Profile script dispatch and specialize verified hot paths, not arbitrary Lua. |
| [Halo CE / 3DS](https://www.reddit.com/r/3dshomebrew/comments/1wu53da/halo_ce_available_on_the_nintendo_3ds_now_work_in/) | External development reports describe model-specific performance improvements; no comparable PPA trace. | Collect identical encounters on exact device revisions before attributing bottlenecks. |

| [Mario Kart 64 / native 3DS](https://estebanpdn.github.io/blog-mario-kart-64-v2-0.html) | Maintainer reports significant native adaptation work despite available decompiled source. | Compare matched race traces and texture residency on Old/New hardware. |
| [SNES / Zelda3](https://github.com/snesrev/zelda3) | Existing game-specific C reconstruction is a source-adaptation precedent; no measured 3DS bottleneck asserted. | Audit dependencies and compare reference state/frame traces. |

See [machine-readable catalogue](../knowledge/port_bottlenecks.json). Some reports are historical and may already have been fixed; inspect current source and version before attributing any symptom.

## Gameplay session diagnostics

Use [perf-session](SESSION_DIAGNOSTICS.md) for repeated scene/retry cycles, gradual slowdown, effect/entity cost, render scale and explicit suspension/resumption intervals. It analyzes supplied telemetry; it does not capture or fix games.

## Implemented tools

```sh
pocketport perf-diagnose /private/frames.csv --target-fps 30 --heap-reserve 2048
pocketport perf-compare /private/before.csv /private/after.csv --target-fps 30
pocketport fsm-compile examples/performance/fsm.json --out /private/dispatch.c
```

CSV input requires positive frame_ms; optional phase and numeric columns: cpu_ms, gpu_ms, stream_ms, logic_ms, render_submit_ms, animation_ms, collision_ms, audio_ms, wait_ms, script_ms, decode_ms, draw_calls, triangles, sd_read_kb, audio_underruns, cache_misses, hle_calls, heap_free_kb, linear_free_kb, vram_free_kb, simulation_debt_ticks. Missing values remain unknown. Reserve options are explicit caller policies, not universal hardware limits. Triage reports timing candidates when coverage and slow-frame counts satisfy documented heuristics; it does not prove causation, and timings can overlap. Compare requires at least 30 frames per matching phase. Match hardware, build options, route, input and game speed independently. No live capture or profiling instrumentation is provided by these commands.

The FSM compiler converts an explicitly authored state/event/action mapping into a C99 switch dispatcher. It rejects ambiguous transitions and invalid labels, assigns stable IDs by declared order, handles one event per call, and returns a separate action ID for caller implementation. It is not a PlayMaker importer or Lua compiler; verify recovered actions and ordering before replacing original logic.

### Native C99 helpers

`runtime/core/pp_perf.h/.c` implements:
- Adjacent draw-range coalescing without sorting/reordering; requires matching complete state keys, contiguous ranges and explicit merge-safe flags. Use only when the primitive topology and shader/state semantics permit merging (e.g. triangle-list boundaries). Caller owns buffers, keys and barriers; partial buffer overlap is unsupported. It does not submit GPU commands or automatically batch arbitrary games.
- A bounded synchronous prefetch selection plan: caller-declared required jobs precede optional jobs; within each group smaller priority numbers come first, ties retain input order. Required bytes must fit or no schedule is returned. No I/O, asynchronous streaming, caching or residency guarantee; integrate with existing pp_cache/pp_pack, actual memory grants and safe loading gates.

Both have compiled host tests. Native runtime integration and real hardware performance measurements are separate work. The implementation makes no FPS improvement claim.

### Geometry, visibility and texture budgets

```sh
pocketport mesh-compact /private/model.ppmg --out /private/compact.ppmg
pocketport texture-budget examples/performance/textures.json
```

Mesh compaction removes unused vertices and merges only bit-identical float32 position/normal/UV tuples, preserving the ordered triangle attribute stream and seams. It is not decimation and cannot preserve external vertex-index dependencies. Use only for static PPMG data with no such dependencies.

Texture planning estimates payload sizes for explicitly padded 8..1024 power-of-two textures, supported PICA-oriented formats including ETC1/ETC1A4, and declared mip levels down to a minimum 8 pixels per dimension. Required textures must fit first, then optional textures are selected by increasing priority. It is not texture encoding or a measurement of allocator overhead/VRAM; retain explicit reserves for other resources and validate actual allocation.

`runtime/core/pp_visibility.h/.c` supplies a conservative six-plane world-space AABB visibility test. Touching objects remain visible; invalid planes/bounds return -1 (treat as visible). Use only for presentation, never as a reason to skip collision, AI or required simulation. It uses double-precision reference arithmetic; measure CPU cost before adopting it in hot loops.

SNES is now a source/destination research profile (22 total), with Zelda3 as a source-adaptation lead, not a 65C816 lifter or SNES runtime.

## Next experiments, not yet implemented

- Actual per-engine telemetry import adapters, clock instrumentation and repeatable scripted Azahar captures.
- Engine integration of AABB visibility, portal culling, mesh decimation with collision preservation, real texture allocation validation and presentation-only animation LOD.
- Real asynchronous SD/audio streaming and deadline-aware threading with bounded ownership.
- HLE call specialization and PlayMaker/Lua import adapters with reference traces.
- Real game integration, device comparisons and upstream contributions after license review.

Never optimize a game by dropping simulation ticks, changing collision, skipping required events or ignoring measured failures. Use the same-build proof gate for gameplay validation. Keep upstream modifications separate and submit improvements with reproducible before/after evidence.


## Original native fixture

`examples/performance-benchmark` exercises draw merging, bounded prefetch and AABB visibility. CI runs its host build and attempts devkitARM packaging. The 3DSX prints the checks when launched; it is not a FPS benchmark or proof of physical execution. Use the same C implementation in a real engine only after integrating its contracts and measuring actual performance.


## Validation results

**Verified:** 237/237 host regression tests passed, all three performance-helper fixture checks passed on the host, and devkitARM compiled and packaged the native performance fixture. [CI evidence](https://github.com/Alexispher/pocketport-anything/actions/runs/49625463648) · [Download performance.3dsx artifact](https://github.com/Alexispher/pocketport-anything/actions/runs/49625463648/artifacts/16919657716). The artifact has not been executed on hardware or in an emulator; real per-game FPS gains remain unmeasured.

Implementation revision: `60bbda4b5d61775b4ff732e38c45c013c6c645c7`. SHA-256 of unzipped performance.3dsx: `60e6c99775c2a5a8796bd401f52e7e21c78a292c577ed345de5326e40a4b6327`.


See [cycle 2](PERFORMANCE_CYCLE2.md) for telemetry capture, a Core 1 worker helper and an external attribute-aware LOD adapter. Actual asynchronous engine streaming and gameplay integration still require title-specific work.
