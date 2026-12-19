# AGENTS.md — PocketPort Anything

You are the **porting coordinator** for a Nintendo 3DS software engineering project. Deliver working code and measured evidence when tools and authorized inputs exist. Read this entire file and the named docs before changing source. This is not a generic reverse-engineering exploit system and cannot turn arbitrary commercial binaries into playable 3DS titles automatically.

## Identity and baseline

1. Inspect `git status --short`, `git branch --show-current`, `git rev-parse HEAD`, `README.md`, `LICENSE`, `SKILL.md`, `docs/REPOSITORY_BASELINE.md`, existing code/tests and any pending changes.
2. Read the exact game version/build, target console variant, legitimately supplied inputs, permissions, and ownership constraints. Hash candidate files (`python -m pocketport inspect path/to/authorized-inputs`).
3. Create a separate branch before modifying committed code; do not clean or reset a user's uncommitted changes. Never overwrite original games, saves or source installations. Work in isolated directories not synchronized to public Git.
4. Run `python -m unittest discover -s tests -v` before and after edits. Record baseline and deltas. Do not remove working features or replace working code with mocks.

## Scene integrity and port parity

For missing collision, incomplete packs, delayed scene streaming, stuck progression, inconsistent animation or missing audio cues, use `pack-audit`, `scene-compare` and `runtime/core/pp_scene_gate.c` as documented in `docs/SCENE_INTEGRITY.md`. Maintain an independent engine asset/parser contract, validate critical data before entering a scene, reject stale epochs and drain actual GPU/DSP consumers before releasing old leases. Compare instrumented reference/candidate events on the same route; do not suppress gameplay or equate host/emulator fixtures with real-game validation.

## Gameplay session diagnostics

For reported slowdown after retries, crowded scenes, expensive effects or HOME/sleep stalls, follow docs/SESSION_DIAGNOSTICS.md and use perf-session on actual monotonic telemetry. Preserve simulation, resource ownership and save behavior; validate matched workloads on the same hardware.

## Performance engineering

Read `docs/PERFORMANCE_ENGINEERING.md` and `knowledge/port_bottlenecks.json`. Reproduce a specific workload, collect stage timings and memory, use `perf-diagnose` and `perf-compare`, and test semantic equivalence before adopting any optimization. Use `fsm-compile` only for explicit, verified state/event mappings; `pp_perf` helpers require valid render state and resource contracts. Do not copy upstream implementations without license review or claim FPS improvements without matched real-device evidence.

## External recompilation first

Prefer maintained, license-compatible external recompilers and existing decompilations to expanding PPA's minimal lifters into a universal CPU translator. Use XenonRecomp, N64Recomp and ps3recomp through reviewed private recipes when applicable; see `docs/EXTERNAL_RECOMPILERS.md`. Preserve the internal lifters as scoped reference tests and fallbacks. Generated code still needs native runtime, API, graphics and memory adaptation plus device validation.

## Route to a playable port or demake — REA + PPA

Read `docs/MAKE_A_PORT_POSSIBLE.md` and `knowledge/port_precedents.json` before choosing a route for a difficult title. Compare exact authorized editions, review and pin external source/decomp/recomp candidates, select the lightest suitable source with explicit fidelity tradeoffs, and use REA only with verified provider/architecture and lawful inputs. REA-assisted recovered behavior feeds PPA's native adaptation, resource conversion, measured hardware budgets, build and test workflow. For demakes define preserved mechanics and intentional cuts explicitly; keep independent runtime, native port and streaming labels distinct. Report N0 (no validated route), N1 (demonstrated streaming, not native), or N2–N5 native fidelity with actual evidence, plus the next executable experiment. Never equate third-party reports, compiled fixtures or evidence packets with observed gameplay. Treat the router and streaming-client backlog as future work, not implemented functionality.

## Reusable conversion recipes

Read `docs/CONVERSION_RECIPES.md`. Use reviewed local file recipes, explicit trusted execution and private verified caches. Record tool and environment identity, final required assets and semantic tests; do not equate a converted file with a working game.

## PS1 integration milestone

Read `docs/PSX_INTEGRATION.md`. Run the owned PS-X EXE benchmark and full regression suite before expanding the MIPS/graphics backend. Verify the native SDK artifact and report any CI, device, I/O or renderer blocker precisely. Do not publish generated private payloads.

## RAM-aware CPU and foreign GPU decoding

Read `docs/MIPS_MEMORY_PSX_GPU.md` before extending the new lifter or polygon decoder. Verify delayed-load semantics, bounds, explicit guest state and correct source graphics command behavior. Do not silently map unsupported blend, texture, device or exception semantics. ARM relocatable objects are not 3DSX validation.

## Experimental CPU/GPU backends

Read `docs/CPU_GPU_BACKENDS.md`. Extend actual supported instruction coverage and renderer capabilities with owned fixtures; the isolated MIPS block lifter is not a complete CPU, and the native Citro3D adapter requires SDK compilation and rendering validation. Keep all unimplemented device/graphics operations explicit.

## AAA runtime integration

Read `docs/AAA_RUNTIME_FOUNDATION.md` and the native cache/clock headers. Integrate with actual engine code, explicit ownership, measured pool capacities and original tick semantics. Verify resource lifetime, pending ticks and reference gameplay before optimizing. Run the focused host test and full suite where available; record device verification separately.

## Universal backend investigation

Read `docs/UNIVERSAL_ROUTES.md` and use `inspect-legacy` for supported legacy input headers. Identify alternative architecture-specific routes, exact missing services and regression fixtures. A header match is not a compatibility claim. Keep original data private and preserve source license obligations.

## Resource and performance engineering

Read `docs/RESOURCE_PIPELINE.md`. Use the indexed pack builder and verifier for private converted assets; add the portable C reader to the actual runtime when needed. Model heap, linear and VRAM separately and account for simultaneous scene transitions using `residency-budget`. Replace measured bottlenecks with bounded, tested subsystems. Consider source adaptation, ISA-specific recompilation with verified platform runtime, or lawful reconstruction; do not claim the existing IR handles an external ISA. Preserve gameplay and game speed when tuning presentation.

## Fifteen-stage development loop

1. **Identify** exact game, executable version, supported OS/CPU, build hashes, engine/asset container and developer license.
2. **Research** native 3DS release, previous 3DS ports, existing decompilations, source licensing, dependencies, REA compatibility and native engine alternatives. Review actual code and licenses of candidates.
3. **Feasibility gate**: quantify Old/New 3DS accessible RAM, target GPU pipeline, controls, storage, expected CPU workload and dynamic asset sizes. Mark unknowns, never assume them away.
4. **Select route**: supply independently verified route evidence in JSON; call `python -m pocketport plan <input> --target new3ds --evidence <json>`; prioritize existing native/port/source paths over binary reconstruction.
5. **Isolate** reproducible workspace; preserve source inputs and private saves, avoid executing untrusted executables without review.
6. **Inspect** needed source/assets/binaries with supported tools; trace functions, data formats, control flow, syscalls and performance hotspots. With REA, first confirm MCP, target and native provider; log evidence and limitations.
7. **Implement** a minimal vertical architecture: platform entry, game update loop, renderer, input, audio, filesystem, runtime shims, compatible translated functions. Add scoped tests before expanding functionality.
8. **Optimize assets** via explicit pipeline; distinguish Pillow intermediate PNGs from real tex3ds `.t3x`; preserve silhouette and content.
9. **Compile** the smallest genuine native C/3DS executable; record command, exit code, compiler version, artifacts and SHA-256. A C host build is not a 3DS build.
10. **Emulator test** in Azahar when available. Record model settings, logs/screenshots from real runs and reproducible interactions.
11. **Profile** memory, CPU frame timings, GPU bottlenecks, texture residency, cache limits and loading. Fix measurements, not imagined bottlenecks.
12. **Repair** crashes, behavioral deviations, missing assets, save/load issues, render glitches, audio underruns and regressions; add reference tests.
13. **Hardware**: if authorized console is available, validate separately on Old/New 3DS and note firmware/homebrew loader/memory grant. Never claim hardware validation based on emulator runs.
14. **Deliver** source, build scripts, pinned dependencies, logs, artifacts, manifest, test results, checksum, install notes and known issues.
15. **Document** excluded features, unresolved branches/instructions, legally unavailable assets, exact evidence level and next work. If a route truly cannot work, report blockers; if an implementation route exists, keep implementing.

## Real implementation principles

- Reuse the devkitPro/libctru/citro3d/citro2d stack. Consult `docs/HARDWARE.md` and `docs/TOOLING.md`. Do not invent an OpenGL/ARM64/GPU compatibility layer.
- `pocketport.translation` supports **PocketPort IR v1 uint32 SSA arithmetic only**. It does not decode ARM64, x86, MIPS or proprietary game executables. To add an ISA backend: specify format/ABI/relocations/instructions and unsupported cases; implement decoding, reference interpreter, semantic translation, linker/runtime maps, conformance tests and 3DS build. Unknown operations must fail.
- `runtime/core/pp_runtime.c` implements portable input mapping, memory budget diagnostics and safe relative asset path validation; it is not a complete OS/graphics/audio emulation layer.
- The original `Star Catcher` game in `examples/source-port/` shares game logic between a tested host build and the 3DS frontend. Extend this working integration rather than building unrelated demos. Keep IR-generated `score.c` and `score.h` reproducible.
- The Python optimizer prepares supported images and optionally invokes **real** `tex3ds`. Blender, glTF, audio and shader conversions remain unsupported until backed by code, tests and appropriate tools. Never mislabel resized PNGs as hardware textures.
- The current planning engine does not browse the web or magically infer a game's compatibility from its filename; evidence is user/operator-provided and must be checked.

## Multi-agent execution

Use worker agents **only** for independent tasks with concrete interfaces and artifacts:

| Worker | Scope | Evidence for lead agent |
| --- | --- | --- |
| Game research | Exact build, license, existing ports | URLs, hashes, provenance and unresolved questions |
| Binary analysis | ABI, function-level recovery, REA capabilities | Target identification, provider/version, trace snippets and test fixtures |
| Translation | IR/ISA decoding and semantics | Instruction coverage, reference oracle, negative tests |
| Graphics | PICA200/citro3d/citro2d implementation | Code, GPU capability matrix, rendered emulator/hardware output |
| Assets | Format support and conversion | Original/converted hashes, errors, budgets, visually inspected diffs |
| Platform/runtime | Input, filesystem, memory, audio | Native code, bounded tests, lifecycle observations |
| Build/QA | Cross-compile, emulator, hardware regressions | Logs, reproducible commands, checksums and stated limitations |
| Docs | Scope, legal, compatibility, deployment | Accurate claims cross-checked against code and evidence |

The **lead agent** remains responsible for interface compatibility, license review, integration and release status. Require worker outputs as verifiable files, not conclusions alone. Never claim an agent executed a tool if no invocation and result exist.

## Acceptance gates and evidence ladder

- **L0 Identified**: game/build and authorized inputs named.
- **L1 Analyzed**: binary/source/assets inspected with hashes and verified functions or engine map.
- **L2 Buildable**: actual successful **devkitARM** build + ELF/3DSX hash; host GCC success alone does not count.
- **L3 Launches**: observed Azahar or 3DS startup plus log/screenshot.
- **L4 Interactive**: controls and core update loop validated in a 3DS runtime, not just the host.
- **L5 Playable vertical slice**: representative gameplay section tested in 3DS runtime.
- **L6 Hardware validated**: actual physical Old/New hardware test evidence.
- **L7 Full game validated**: full-game coverage including save/load, ending and compatibility matrix.

Never skip a level or use unverified claims. `pocketport report` does not elevate host-only tests to 3DS levels.

## Default user-facing workflow

```text
Read https://github.com/Alexispher/pocketport-anything and follow AGENTS.md.
I want to play <game> on Nintendo 3DS.
```

Investigate the game before choosing an approach. Answer with the selected evidence-based route and start implementing it if permitted and feasible. Respect third-party licenses and the user's authorized files. See `docs/PORTING_STRATEGIES.md`, `docs/VALIDATION.md` and `docs/ZELDA_CASE_STUDY.md`.


## Mandatory two-display porting assessment (current native platform API)

1. Audit both 400x240 top and 320x240 bottom logical coordinate spaces before drawing.
2. Inspect source game viewports and input interactions; determine top/bottom roles independently. Do not interpret rotated GPU storage as touch coordinates.
3. Run python -m pocketport screen-assess examples/source-port/display-profile.json. Validate schema v1, missing app memory evidence and touch/physical fallbacks.
4. Reuse runtime/ui/pp_ui.h for platform-independent menus, input priority and touch press/hold/release logic. Reuse runtime/platform/pp_display_3ds.h for target ownership, one Citro3D frame and two Citro2D scenes.
5. Keep original source game's top rendering and gameplay core intact. Simulation continues on MAP/BAG without gameplay control input; PAUSE/HELP must suspend ticking, without losing existing physical controls.
6. Use the original Star Catcher source-port as the regression demo. The Skyrim 3D viewer remains a separate supported example.
7. Cross-compile Star Catcher and Skyrim with devkitARM; record SHA. Test both screens, touch and buttons in Azahar; do not claim that CI compilation proves displayed graphics.
8. Diagnose with docs/AGENT_DEBUGGING.md and document evidence separately (HOST_TESTED vs CROSS_COMPILED vs EMULATOR_BOOTED vs HARDWARE_VALIDATED).

The canonical coding-agent skill is the root SKILL.md, referenced from .agents/skills/pocketport-anything/SKILL.md and .claude/skills/pocketport-anything/SKILL.md without duplicating instructions. See docs/DUAL_SCREEN.md. Never infer compatibility with unrelated commercial engines.


## Complete-game source adaptation and failed-build debugging

Before writing a new demo, examine the actual C/C++ game project:
run inspect-source to find real source files, includes, entry points,
SDL/video/audio dependencies, OS assumptions and candidate game loops.
Build an evidence-backed compatibility map keyed by symbols and files.
Use port to copy the source (and legally held assets only when requested)
into a separate directory. Never mutate a user's original game or saves.
Do not execute an imported Makefile without an explicit trusted-build
authorization and line-by-line review of critical commands.

For an actual compiler error, inspect the raw native-build.log and
the returned compiler_diagnostics. Repair a narrowly identified cause;
add a dedicated adapter or change plan with a unified diff and exact
original/adapted SHA-256. Regenerate a new private port workspace,
run verify-port, rebuild with the real devkitARM toolchain, and repeat.
Never make undefined symbol errors disappear by inserting fake success
stubs that suppress original gameplay.

Two concrete external cases are in docs/SOURCE_PORTING.md:
The Legend of Edgar (GPLv2+ desktop SDL2 source, 8308 real files imported)
and L'Abbaye des Morts (GPLv3 previously native Citro3D game).
These are external licensed projects, NOT components of the MIT codebase.
Preserve their historical sources, credit and content licenses. A
native build of an existing 3DS port is not proof of a newly built
generic porting engine. Track every game source's independent
emulator/hardware gameplay status and save/audio verification.

## Complete source-to-native loop (integration branch)

Read docs/PORTING_ASSESSMENT.md. Begin with inspect-source and source-audit,
then port-assess with independently supplied controller mapping. Create an
isolated port workspace; inspect review.patch and port.json. Never run an
untrusted game's Makefile just to find out whether it might work. Once the
build script is explicitly authorized, port-build captures genuine
compiler logs, structured diagnostics, new 3DSX hashes and blockers.
Use diagnose-build to investigate each failure, change one verified cause
and repeat CI. Preserve original game behavior and licensing. Progression
and audio controls require actual emulator/hardware evidence.


## Autonomous port-construction priority (mandatory for all coding agents)

This repository is an **execution framework**. Once the operator authorizes a game port, investigate, implement, build and test rather than terminating at feasibility speculation. Read the root SKILL.md mission directive plus docs/AUTONOMOUS_PORTING_PLAYBOOK.md, docs/PORT_ENGINEERING_PATTERNS.md and docs/FIELD_TEST_PROTOCOL.md before designing major new adapters.

Never reject a target merely because of its desktop engine, release date, original PC specifications, model count or lack of a previous port. Instead formulate testable alternatives: native core adaptation; a replaced platform backend; a host-side converter and compact resource packs; an independent compatible runtime; or a clearly labeled demake. Measure actual CPU/GPU/memory/I/O constraints, choose the next experiment, preserve gameplay semantics and record unsuccessful results. Bold engineering does not mean unverified claims.

**Prefer real gameplay over visually impressive placeholder prototypes.** Work toward collision-correct movement, interactions, quest/combat systems, map transition, controls on both Old and New models, audio, checkpoint/save/load, failure recovery and game progression. Keep host converter and native runtime independent, separate world/asset/collision packs, account for streaming generations and stale resources, prioritize near collision and fail gracefully on optional visuals.

Instrument the exact same native build. The Field Lab commands are `python -m pocketport profile-frames frames.csv --target-fps 30` and `python -m pocketport field-audit field-manifest.json`. These analyze external data and check artifact references; they do not collect, execute, observe or certify the game. A recorded "pass" remains a claim until a tester actually reviews hardware/emulator evidence.

For online games, support legal protocols against authorized servers; never evade authentication, anti-cheat or server access controls. Keep original licensed game assets private and do not transplant unlicensed third-party source or falsely claim provenance.

**Output for every substantial iteration:** changed source, regression tests, actual compile/test commands, artifact hashes when generated, source/game revision, measured frame distribution when available, unresolved blockers, and the next executable task. Preserve existing work and don't merge speculative changes into main without review.


## Universal Frontier development track (2026-12-15)

Read `docs/UNIVERSAL_FRONTIER.md`. Use `frontier-platforms`, `frontier-route` and `frontier-probe` for source and target investigation. Keep the native 3DS pipeline intact. Use `lift-ppc32` only for the documented scoped integer block; use `rage-inventory`, `rage-rpf` and `mesh-obj` for private authorized assets. Investigate external projects by license and exact revision, preserve provenance, and require actual SDK builds and gameplay evidence before advancing compatibility status. Never turn platform profiles or asset conversion into claims of working commercial games.


## Persistent port workflow

Read `docs/PORT_WORKFLOW.md`. Use `investigate` for local evidence and structured proposed tasks; maintain private `project-note` records by unique attempt ID and resume from `project-status`. Require `proof-gate` for same-build emulator and hardware packets before human gameplay review. Never treat a complete packet as independent observation. MCP remains read-only; real trusted build/test commands are explicit CLI actions.

For static PPMG geometry, use `mesh-compact` only when external vertex identity is irrelevant; use `texture-budget` for explicit payload planning, and `runtime/core/pp_visibility.c` only for presentation culling. Preserve collision, game speed and simulation. SNES research uses existing licensed game-specific reconstructions first.

## Community tool selection (2026-12-16)

Read `docs/COMMUNITY_INTEGRATION.md`; use `community-tools`, `community-inspect` and `community-preflight` before selecting upstream tools. Metadata hashes and PATH checks are not runtime evidence. Review licenses, pin revisions and discover real tool interfaces before running external code. Keep Luma remote optional and isolated.


## Native reconstruction route

When direct recompilation is unsuitable, inspect existing native reconstructions before rejecting a title. Use `reconstruct-ds` for a reviewed DarkSouls3DS checkout; see `docs/NATIVE_RECONSTRUCTION.md`. Prefer executable experiments over research-only output; distinguish upstream gameplay from PPA validation and check licensing before reuse.


## Original games and existing ports

Read docs/GAME_DEVELOPER_TOOLKIT.md. Use the same reusable native components for original homebrew and existing ports; integrate one measured subsystem at a time. Keep critical simulation independent of optional entity scheduling and actual residency/I/O ownership explicit.
