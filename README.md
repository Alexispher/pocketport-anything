<div align="center">

# 🎮 PocketPort Anything

### Investigate anything. Engineer the port. Prove it runs.

**An open-source, AI-assisted research and engineering framework for adapting games to Nintendo 3DS.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Target: Nintendo 3DS](https://img.shields.io/badge/Target-Nintendo%203DS-e60012)](docs/HARDWARE.md)
[![Status: Experimental](https://img.shields.io/badge/Status-Experimental-orange)](docs/COMPATIBILITY.md)
[![GitHub Actions](https://github.com/Alexispher/pocketport-anything/actions/workflows/tests.yml/badge.svg)](https://github.com/Alexispher/pocketport-anything/actions)

**[Quick Start](#-quick-start) · [Features](#-what-works-today) · [AAA Ambitions](#-aaa-game-research-program) · [Architecture](#-architecture) · [Progress](#-development-progress) · [Roadmap](#-development-roadmap) · [AI Agents](#-ai-agents-and-skills) · [Contributing](#-contributing)**

</div>

---

> [!IMPORTANT]
> **“Anything” describes the scope of investigation, not a promise of universal compatibility.** PocketPort Anything is **not** a Switch/Switch 2 emulator, a one-click commercial-game converter, or a complete ARM64/x86/MIPS-to-ARM11 recompiler. Its function pipeline translates supported original machine-code regions to portable C99, with explicit guest memory and native builds. The progress panel counts engineering milestones, not arbitrary game compatibility.

<!-- BEGIN DEVELOPMENT PROGRESS -->
## 📊 Development progress

Completed milestones across the engineering tracks.

| Engineering track | Progress | Milestones |
| :--- | :--- | ---: |
| [Source engineering](docs/DEVELOPMENT_PROGRESS.md#source-engineering) | `████████░░` **80%** | 4/5 |
| [Asset pipeline](docs/DEVELOPMENT_PROGRESS.md#asset-pipeline) | `████████░░` **80%** | 4/5 |
| [Runtime & memory](docs/DEVELOPMENT_PROGRESS.md#runtime--memory) | `████████░░` **80%** | 4/5 |
| [Scene integrity](docs/DEVELOPMENT_PROGRESS.md#scene-integrity) | `████████░░` **80%** | 4/5 |
| [Performance engineering](docs/DEVELOPMENT_PROGRESS.md#performance-engineering) | `████████░░` **80%** | 4/5 |
| [Native graphics & controls](docs/DEVELOPMENT_PROGRESS.md#native-graphics--controls) | `████████░░` **80%** | 4/5 |
| [MIPS translation](docs/DEVELOPMENT_PROGRESS.md#mips-translation) | `██████░░░░` **60%** | 3/5 |
| [ARM64 translation](docs/DEVELOPMENT_PROGRESS.md#arm64-translation) | `██████░░░░` **60%** | 3/5 |
| [x86-64 translation](docs/DEVELOPMENT_PROGRESS.md#x86-64-translation) | `██████░░░░` **60%** | 3/5 |
| [Native delivery](docs/DEVELOPMENT_PROGRESS.md#native-delivery) | `██████░░░░` **60%** | 3/5 |

[Milestone breakdown and evidence](docs/DEVELOPMENT_PROGRESS.md) · Progress reflects tracked milestones, not game compatibility.
<!-- END DEVELOPMENT PROGRESS -->

## 🚀 Native Function Pipeline — v0.6.0 (December 19, 2026)

**Machine code → typed function IR → portable C99 → native Nintendo 3DS project.**

- **ARM64 / x86-64:** shared IR, basic-block recovery, integer and scalar floating-point operations, guest RAM addressing, flags, conditional branches, direct/indirect calls, checked jump tables, and AAPCS64, System V and Win64 integer calling conventions.
- **MIPS32 / PS1:** separate C99 backend preserves the R3000 load-delay profile and adds an O32-oriented MIPS32 function profile with likely branches, HI/LO, scalar COP1, bounded indirect dispatch and explicit overlay relocation.
- **Graphics and controls:** PICA200 RGBA8 Morton packing, linear vertex pools, order-preserving material batching, a native textured scene with an independent bottom-screen HUD, and configurable D-Pad, Circle Pad, C-Stick, touch and optional gyroscope bindings.
- **Runtime:** budgeted region arenas, generation-safe fixed pools, verified pack ranges, native LZ4 cache loading, distance/budget-selected LOD, pinned meshoptimizer adapter, worker lifecycle, and frame-time/memory telemetry rings with CSV export.
- **Delivery:** hashed project inputs, generated C99, native build logs, 3DSX checksums, emulator smoke procedures and an original Star Catcher translated-scoring integration. **302 host regression tests** passed locally; [three-ISA CI evidence](https://github.com/Alexispher/pocketport-anything/actions/runs/50485826139). On-device certification: `UNVERIFIED_ON_HW`.

```sh
pocketport lift-function function.bin --isa arm64 --out function.c
pocketport function-project function.bin --isa arm64 --arg 19 --arg 23 --expect 42 --out work-private/function
pocketport function-build work-private/function --execute-trusted-build
pocketport function-build work-private/function --native --execute-trusted-build
pocketport asset-lz4 asset.bin --out asset.ppl4
```

Use reviewed raw code regions, explicit ABI/entry/addresses and optional RAM images. Existing source-port, asset recipe and PS-X EXE pipelines remain available. [Function pipeline and integration contract](docs/FUNCTION_PIPELINE.md).

## 🚀 New Update — Scene Integrity & Port Parity (December 19, 2026)

**Keep gameplay correct even when streaming, asset conversion or scene transitions fail.** New local pack audits detect incompatible parser versions, missing collision or other required assets, incomplete copies, bad headers and SHA-256 mismatches before gameplay. A portable allocation-free C99 scene gate keeps the active scene until critical resources are validated, rejects stale worker completions and requires the caller's real consumer-fence confirmation before commit. Deterministic event comparison identifies missing audio cues, animation or progression state, timing and ordering regressions in instrumented reference/candidate traces.

```sh
pocketport pack-audit engine-contract.json pack-manifest.json /private/converted
pocketport scene-compare reference.json candidate.json --tolerance-ms 25
```

[Integration guide and original fixture](docs/SCENE_INTEGRITY.md). Integrate with the existing world residency, prefetch and cache helpers; test on Old/New 3DS separately. These are original reusable components, not game-specific fixes or hardware performance claims.

## 🚀 New Update — Gameplay Session Diagnostics (December 17, 2026)

Diagnose progressive slowdown after retries, declining free memory, expensive graphical effects, crowded scenes, changing render scale and slow HOME/sleep transitions. The new `perf-session` command analyzes recorded telemetry across repeated workloads and measures explicit suspend/resume intervals without counting intentional sleep as a stall.

```sh
pocketport perf-session session.csv --target-fps 30
```

**Verified:** 257/257 host regression tests passed, including five new session diagnostics tests; native PSX fixture and Skyrim CI workflows passed. Actual game instrumentation and on-device performance validation remain separate. [Integration guide](docs/SESSION_DIAGNOSTICS.md) · [CI evidence](https://github.com/Alexispher/pocketport-anything/actions/runs/50111774083).

## 🚀 New Update — Game Developer Toolkit (December 16, 2026)

Original MIT C99 world residency planning and distance-staggered optional entity updates, usable by existing ports and new homebrew. Integrated into the native performance fixture and mandatory emulator CI, with additional negative tests. Credits: bukovinianforest and oneup03 for architectural references. [Integration guide](docs/GAME_DEVELOPER_TOOLKIT.md). New CI pending.

## 🚀 New Update — Native Reconstruction (December 16, 2026)

Build an existing reviewed native game reconstruction rather than assuming direct binary translation is mandatory. New `reconstruct-ds` adapter orchestrates DarkSouls3DS's local build and distribution verification, with private outputs and SHA-256 evidence. Credit: bukovinianforest. See [Native reconstruction](docs/NATIVE_RECONSTRUCTION.md). Real upstream execution and game validation remain pending.

## 🚀 New Update — Community Integration (December 16, 2026)

**New real-emulator CI gate:** the owned performance fixture emits a debug success marker; an isolated pinned MCP-Azahar container launches the native artifact, asserts the marker and captures screenshots. Results pending CI; not a commercial-game test.

A community-driven expansion: 13 upstream tools mapped into PS1/N64 recompilation, native graphics, agent-assisted research and validation routes. New CLI commands `community-tools`, `community-inspect` and `community-preflight` provide structured selection, local metadata hashes and executable discovery. A new PSX2CTR trusted recipe invokes the documented PS-X EXE lifter and bundles its private generated C output. Existing recompilation recipes remain intact. New opt-in `azahar-test` and `luma-snapshot` commands invoke reviewed external QA tools and retain local evidence. `rt64-build` orchestrates existing reviewed N64 native projects and `stereo-shift` calculates bounded stereo geometry. External SDK execution and hardware validation remain pending; this is not a claim of complete integration.

[Community integration guide and credits](docs/COMMUNITY_INTEGRATION.md)

## 🚀 Performance Engineering — December 15, 2026

Use PPA to diagnose and improve existing 3DS ports as well as create new ones. The new [performance engineering guide](docs/PERFORMANCE_ENGINEERING.md) surveys 17 third-party cases and source-adaptation precedents, with source links and concrete next experiments. New tools include measured bottleneck triage, matched-phase comparisons, explicit FSM-to-C99 dispatch, order-preserving adjacent draw merging and bounded required-first prefetch planning, exact static mesh compaction, texture payload budgets and conservative AABB visibility. SNES joins the platform research matrix (22 profiles). See the guide for scope. Real per-game speedups are not yet measured.

**Verified:** 237/237 host regression tests passed, all three performance-helper fixture checks passed on the host, and devkitARM compiled and packaged the native performance fixture. [CI evidence](https://github.com/Alexispher/pocketport-anything/actions/runs/49625463648) · [Download performance.3dsx artifact](https://github.com/Alexispher/pocketport-anything/actions/runs/49625463648/artifacts/16919657716). The artifact has not been executed on hardware or in an emulator; real per-game FPS gains remain unmeasured.

```sh
pocketport perf-diagnose frames.csv --target-fps 30
pocketport perf-compare before.csv after.csv
pocketport fsm-compile examples/performance/fsm.json --out dispatch.c
pocketport mesh-compact model.ppmg --out compact.ppmg
pocketport texture-budget examples/performance/textures.json
```

## 🚀 REA + external recompilation (December 15, 2026)

**Build ports and demakes with established reverse-engineering and recompilation tools, not a universal lifter.**

- Trusted, resumable recipes for **XenonRecomp, N64Recomp and ps3recomp**; a local adapter bundles generated C/C++ into private, integrity-checked archives.
- A practical [port and demake engineering manual](docs/MAKE_A_PORT_POSSIBLE.md) for REA users, with edition selection, hardware budgets, third-party precedents and fidelity levels N0–N5.
- Integrated investigation, persistent project history and same-build proof gates, with structured CLI and read-only MCP tools.
- **227/227 host regression tests passed**, including three synthetic external-recompiler adapter contract tests. See [CI run 49619889672](https://github.com/Alexispher/pocketport-anything/actions/runs/49619889672). Actual upstream game recompilation and on-device gameplay have not been verified.

[External recompilers](docs/EXTERNAL_RECOMPILERS.md) · [REA + PPA manual](docs/MAKE_A_PORT_POSSIBLE.md) · [Port workflow](docs/PORT_WORKFLOW.md) · [Agent skill](SKILL.md)

## 🚀 Universal Frontier — v0.5.0 (December 15, 2026)

**The largest architecture expansion of PocketPort to date.** PPA is still a CLI and AI-agent engineering framework, not a GUI or an emulator. Nintendo 3DS remains its primary implemented native target.

- **21 platform profiles:** PlayStation 1–5, Xbox/Xbox 360/Xbox One, Switch/Switch 2, Wii/Wii U/GameCube/N64, PSP, GB/GBC/GBA, Old/New 3DS and PC. Both source and destination investigation are supported.
- **Machine-code translation:** scoped MIPS-I, PPC32/PPC64, ARM32/ARM64, Thumb, x86/x86-64 and SM83 subsets to portable C99. Selected guest memory and flag semantics are implemented; full ISA/ABI support is not.
- **Executable mapping:** ELF32/64, PE32/PE32+, DOL, 3DSX, XBE, NSO, NRO and PBP; bounded extraction of unrelocated file-backed code.
- **AAA research:** GTA IV and GTA V research tracks, RPF metadata, RAGE asset inventory, and triangulated OBJ to the existing PPMG geometry format.
- **Validation:** **220/220 host regression tests passed; nine original architecture/memory benchmark checks passed on PC; genuine devkitARM 3DSX builds succeeded.** Skyrim CI also passed separately. The native benchmark has not yet been launched in an emulator or on hardware.

[Full CI evidence](https://github.com/Alexispher/pocketport-anything/actions/runs/49617076590) · [Download native Frontier benchmark](https://github.com/Alexispher/pocketport-anything/actions/runs/49617076590/artifacts/16917696069) · [Technical documentation](docs/UNIVERSAL_FRONTIER.md) · [Validation ledger](docs/VALIDATION_THIS_RELEASE.md)

```sh
python -m pocketport frontier-platforms
python -m pocketport frontier-route xbox360 new3ds
python -m pocketport frontier-route new3ds pc --has-source
python -m pocketport image-map /private/game.elf
python -m pocketport extract-code /private/game.elf --segment load-0 --offset 0 --count 16 --out /private/block.bin
python -m pocketport lift-isa /private/block.bin --isa arm64 --out /private/arm.c
python -m pocketport lift-ppc-memory /private/ppc.bin --bits 64 --out /private/ppc.c
python -m pocketport lift-retro /private/gb.bin --isa sm83 --out /private/gb.c
python -m pocketport research "GTA IV"
python -m pocketport research "GTA V"
python -m pocketport rage-inventory /private/rage-export
python -m pocketport mesh-obj /private/mesh.obj --out /private/mesh.ppmg
```

### Make a port possible — REA + PPA

**Reverse engineering is the beginning. Native adaptation is the goal.** PPA is designed to complement [REA](https://github.com/morluto/rea) for developers building Nintendo 3DS ports, independent runtime reconstructions and demakes: investigate the original, recover testable behavior, select a lighter source edition where appropriate, adapt CPU/API/asset dependencies, build a playable slice and validate it.

Read the new **[How to make a port possible](docs/MAKE_A_PORT_POSSIBLE.md)** manual and [machine-readable third-party precedents](knowledge/port_precedents.json). It includes Dark Souls, Hollow Knight, GTA, RE4, Halo, Dreamcast examples, an edition-first routing procedure, hardware budgets, and fidelity levels N0–N5. Third-party reports are research leads, not PPA test results. Streaming is a separate fallback, never a native port.

The integrated agent workflow has also been merged (PR #17): **224/224 host regression tests passed**, with successful native fixture compilation in [CI run 49618594867](https://github.com/Alexispher/pocketport-anything/actions/runs/49618594867). Physical device and emulator gameplay remain unverified.

### External recompilation first

PPA now includes a trusted local adapter and example recipes for **XenonRecomp, N64Recomp and ps3recomp**, wrapping generated code directories into private, cacheable ZIPs. See [External recompilers](docs/EXTERNAL_RECOMPILERS.md). Reuse established recompilers and REA-assisted recovery rather than reinventing full CPU translation. Synthetic adapter tests are included; actual upstream game recompilation and native 3DS runtime integration remain unverified.

### Integrated agent workflow

```sh
pocketport investigate /private/game --source ps1 --target new3ds
pocketport project-note /private/notes --id attempt-001 --stage build --outcome fail --summary "Missing dependency"
pocketport project-status /private/notes
pocketport proof-gate /private/evidence/gate.json
```

The workflow produces machine-readable tasks, preserves attempts and requires matching emulator/hardware evidence packets before independent review. Read [Port workflow](docs/PORT_WORKFLOW.md). An evidence packet does not certify actual gameplay.

**What remains:** the next acceptance gate is an independently observed end-to-end port of an authorized real game, including emulator execution, representative gameplay and physical 3DS telemetry. No full commercial title or additional native destination runtime is claimed compatible merely because its ISA or format is recognized.

## 🚀 New Update — December 14, 2026 (v0.4.6)

**Reusable external tool integration and resumable asset conversion.**

- Explicitly trusted, dependency-ordered conversion recipes with content-addressed caching and checked output contracts.
- Reuse verified stages after failure or restart; changed inputs or tool fingerprints invalidate affected stages.
- Real FFmpeg and tex3ds media recipe, with a tool research matrix for architecture-specific recompilers, managed engines, source recovery and 3DS asset preparation.
- Eight new local tests passed, including real FFmpeg conversion and reuse.

See [Conversion Recipes](docs/CONVERSION_RECIPES.md) for the command, integration boundaries and required validation. **198/198 full regression tests passed**, including real FFmpeg and tex3ds recipe CLI and cache reuse, and the previous native 3DSX benchmark was rebuilt successfully. See [CI run 49448895977](https://github.com/Alexispher/pocketport-anything/actions/runs/49448895977). No commercial game compatibility is claimed.

## 🚀 New Update — December 14, 2026 (v0.4.5)

**PS1 integration milestone: from synthetic PS-X EXE to compiled C99.**

- Guest-address J/JAL/JR/JALR dispatch within the known code region, preserving delayed load/branch state.
- Explicit PS1 RAM mirrors, scratchpad and fail-closed MMIO callback bus.
- Reference CLUT/texture-page sampling and BGR555/STP, color modulation, semi-transparency and mask calculations.
- Original end-to-end synthetic executable benchmark and devkitARM 3DSX build recipe.
- CI workflow for full host regression, actual CLI smoke test and native fixture packaging.

```sh
python -m pocketport psx-fixture /tmp/pp-fixture.exe
python -m pocketport inspect-legacy /tmp/pp-fixture.exe
python -m pocketport prepare-psx /tmp/pp-fixture.exe --code-bytes 64 --out /tmp/pp-generated.c
```

See [PSX Integration](docs/PSX_INTEGRATION.md). **190/190 full host regression tests passed, actual CLI smoke test passed, and a native devkitARM 3DSX benchmark was built and uploaded** in [CI run 49447797887](https://github.com/Alexispher/pocketport-anything/actions/runs/49447797887). Twenty-three locally available tests and two ARM11 object builds also passed. [Synthetic benchmark artifact](https://github.com/Alexispher/pocketport-anything/actions/runs/49447797887/artifacts/16836011950). Emulator and physical console execution remain unverified. GPU reference pixel math is not yet a native graphics translator, and no commercial game compatibility is claimed.

## 🚀 New Update — December 14, 2026 (v0.4.4)

**CPU memory semantics and foreign GPU command decoding.**

- New MIPS-I RAM-aware static lifter: byte/halfword/word loads and stores, both byte orders, R3000A-style load delay, signed comparisons, variable shifts and resumable local branch slots.
- PS1 GP0 polygon packet decoder with flat/Gouraud color, texture coordinates, CLUT/page and blend metadata; individual BGR555/STP texel decoding.
- Eight new focused host tests plus four previous CPU/geometry tests passed. Generated C and GP0 decoder also compiled to ARM11-targeted relocatable objects with Clang.

```sh
python -m pocketport lift-mips-memory /private/raw-block.bin --endian little --out /private/lifted.c
```

See [MIPS Memory and PS1 GPU](docs/MIPS_MEMORY_PSX_GPU.md). These are scoped CPU and GPU foundations, not a complete game recompiler or renderer. Full suite, full CLI integration, devkitARM linking, emulator and hardware execution remain unverified.

## 🚀 New Update — December 14, 2026 (v0.4.3)

**Experimental CPU and graphics backend foundation.**

- Static C99 generation from a bounded register-only subset of real MIPS-I machine instructions, including local branches and delay slots.
- Portable validated triangle geometry expansion.
- Experimental native Citro3D adapter for basic normalized material, blending, depth and triangle submission (SDK build and device validation pending).
- Four focused host tests passed; exact tested source/test blobs verified after publication.

See [CPU and GPU Backends](docs/CPU_GPU_BACKENDS.md) for commands, supported instructions, integration contracts and remaining work. No complete ISA, console runtime, GPU command decoder or AAA game compatibility is claimed. The full suite and new CLI integration have not been run.

## 🚀 New Update — December 14, 2026 (v0.4.2)

**AAA runtime foundation: bounded resource residency and fixed-tick simulation.**

- Portable C99 fixed-tick accounting: exact fractional accumulation, bounded catch-up work and observable retained simulation debt.
- Portable C99 fixed-capacity cache with caller-owned storage, shared pins, LRU eviction of unpinned resources and failure-safe load/reset behavior.
- Focused native host fixture and Python regression harness; both tested successfully, including an undefined-behavior-sanitized C run.
- Expanded AAA engineering guide covering graphics parity, audio deadlines, dynamic effects, asset lifetimes, module resolution, PGO, installation, lifecycle and gameplay regression.

See [AAA Runtime Foundation](docs/AAA_RUNTIME_FOUNDATION.md) for integration and known limits. These are reusable native components, not a complete AAA engine or proof of any commercial game running. Full-suite regression, devkitARM build, game integration and device testing remain outstanding.

## 🚀 New Update — December 14, 2026 (v0.4.1)

**Expanded legacy input investigation and universal backend research.**

- Read-only PS-X EXE, N64 (all three common byte orders) and DOL header inspection with bounded validation.
- Architecture-specific research matrix for legacy consoles, PC, managed code and modern engines.
- Expanded requirements for game-speed parity, audio deadlines, GPU semantics, Old/New hardware, clean upgrades and reproducible crash diagnosis.

```sh
python -m pocketport inspect-legacy /private/main.dol --format dol
```

See [Universal Porting Routes](docs/UNIVERSAL_ROUTES.md). Four additional synthetic host tests passed; full regression, CLI execution and console validation remain outstanding. No universal binary translation or new game compatibility is claimed.

## 🚀 New Update — December 14, 2026 (v0.4.0)

**Resource streaming foundation and memory-budget engineering.**

- Deterministic indexed resource packs with content deduplication, SHA-256 and CRC32 verification.
- Portable C99 selective resource reader: no internal heap allocation, bounded reads and caller-owned buffers.
- Scene and transition residency analysis for heap, linear memory, VRAM and shared application memory.
- Expanded engineering workflow for source adaptation, static recompilation research, PICA200 graphics translation, offline asset conversion and performance profiling.
- Package and module versions synchronized at 0.4.0.

```sh
python -m pocketport pack-resources assets.json --out world.ppp
python -m pocketport verify-resource-pack world.ppp
python -m pocketport residency-budget memory.json
```

See the [Resource Pipeline guide](docs/RESOURCE_PIPELINE.md) for manifests, runtime integration, limits and acceptance tests. Seven new host tests passed on synthetic inputs; full regression, console builds, emulator and hardware performance remain unverified for this update. This is infrastructure, not a universal recompiler or a claim of newly playable commercial games.

## 🚀 Autonomous Porting Field Lab

The root [SKILL.md](SKILL.md) now directs coding agents to **implement, adapt, profile and verify genuine 3DS gameplay**, not stop at unsupported "impossible" verdicts. This is an aggressive engineering workflow, **not** an assertion that any arbitrary retail game already runs.

- **[Autonomous Porting Playbook](docs/AUTONOMOUS_PORTING_PLAYBOOK.md)** — end-to-end route choices, native runtime, PC conversion, gameplay progression and experimental debugging.
- **[Engineering Patterns](docs/PORT_ENGINEERING_PATTERNS.md)** — implementable contracts for indexed asset packs, visibility culling, streaming, collision, multi-layer controls, audio and online state.
- **[Field Test Protocol](docs/FIELD_TEST_PROTOCOL.md)** — independent frame telemetry, percentile analysis, same-build 3DSX evidence and real-device acceptance.

Once a game runtime has instrumented and recorded real frames, analyze them with:

    python -m pocketport profile-frames /path/to/frames.csv --target-fps 30

For a private artifact/evidence manifest from an actual test run, use:

    python -m pocketport field-audit /path/to/field-manifest.json

These commands are **read-only analyzers**; they neither record a console nor certify gameplay from a filename or a reported pass. The native gameplay systems described in the playbook are implementation goals unless specifically backed by code and tests.

## Updating PocketPort Anything

For official Git checkouts on `main`, run `python -m pocketport check-update` to compare your checkout with the official upstream revision. Run `python -m pocketport update` to explicitly fetch and fast-forward a clean checkout. Local changes, untracked files and forks are not overwritten; divergent histories are refused. For older checkouts, first use `git pull --ff-only` from the official repository (after backing up local work). Non-editable Python installations must be reinstalled separately.

Update requests contact GitHub only when explicitly invoked. There is no client usage telemetry, background tracking or automatic installation. Aggregate clone statistics, if published, come from GitHub repository traffic, not from PPA installations.

## 🌌 The vision

**What if an AI coding agent could investigate *any* game, understand what makes it run, locate reusable implementations, plan a Nintendo 3DS adaptation, build the necessary components, and prove what actually works?**

That is the ambition behind **PocketPort Anything**.

The project is designed to grow from a reproducible porting toolkit into a research-driven, engine-aware framework. Rather than maintaining a small whitelist of compatible titles, the long-term approach is to:

1. **Identify** a game, its engine, architecture, formats, and dependencies.
2. **Research** existing source ports, decompilations, recompilers, SDKs, forks, and prior attempts.
3. **Choose** the strongest engineering route: native source port, reconstruction, asset adaptation, targeted reimplementation, or a clearly labeled alternative.
4. **Adapt** graphics, audio, input, filesystem, memory use, and executable behavior to 3DS constraints.
5. **Build** reproducibly using the real Nintendo 3DS toolchain.
6. **Validate** with unit tests, native builds, emulators, and—when available—physical hardware.
7. **Record** evidence and reusable knowledge for future games.

The focus is ambitious: **large, complex 3D games and their engines**. Small original demonstrations are used to validate the infrastructure, **not** presented as finished AAA ports.

## 📍 Project status

| Area | Current implementation | Evidence / boundary |
|---|---|---|
| Python CLI | **Implemented** | Inspection, planning, initialization, translation, asset optimization, builds, tests, reports |
| File inventory | **Implemented** | SHA-256, file signatures and read-only inventory |
| NUP v1 metadata inspection | **Implemented** | Header and authenticated index inspection; no extraction or game execution |
| PocketPort IR → C99 | **Implemented, limited** | Defined uint32 IR subset; **not** arbitrary machine code |
| IR interpreter and equivalence checks | **Implemented** | Host-side comparison against compiled generated C |
| Original C game runtime | **Implemented** | Star Catcher gameplay core and deterministic host tests |
| Native 3DS examples | **CROSS_COMPILED (specific apps)** | Genuine devkitARM builds of Star Catcher (dual-screen) and limited Skyrim 3D viewer; same-build dual-screen pixels unverified |
| Asset image preparation | **Implemented** | Pillow-based resizing/padding; optional `tex3ds` integration |
| Automated host tests | **Implemented** | Python and native C regression coverage |
| Engine fingerprinting across AAA games | **Experimental** | Bounded family/header candidates; not full game verification |
| Public GitHub port candidate discovery | **Experimental** | Optional metadata-only search; no verification of builds, branches or gameplay |
| Machine-code function lifting/recompilation | **Implemented** | ARM64/x86-64 typed IR and MIPS C99 backends with explicit guest RAM, calls and function-level differential evidence |
| Full AAA game port | **Not demonstrated** | No commercial game claimed playable |
| Physical 3DS performance validation | **Not demonstrated here** | Requires device/toolchain and repeatable measurements |

**Version note:** current source package and Python module metadata are synchronized at **0.6.0**. Older archives and historical validation records retain their original version labels.

> [!NOTE]
> Earlier host-side validation reported passing regression tests and a working native demonstration. These do **not** prove that any AAA game—or even the example—has been successfully launched on a physical Nintendo 3DS. See [validation records](docs/VALIDATION_THIS_RELEASE.md).

## 🚀 Quick start

### Requirements

- **Python 3.10+**
- A C compiler such as GCC or Clang for host-side native tests
- Optional: Pillow for image processing
- Optional: devkitPro/devkitARM and 3DS libraries for console builds

Clone the repository:

```bash
git clone https://github.com/Alexispher/pocketport-anything.git
cd pocketport-anything
```

Run the environment diagnostics:

```bash
python -m pocketport doctor
```

Inspect a directory **without modifying its files**:

```bash
python -m pocketport inspect examples/asset-pipeline/assets
```

Generate an evidence-gated porting plan:

```bash
python -m pocketport plan examples/asset-pipeline/assets --target new3ds
```

Run the tests:

```bash
python -m unittest discover -s tests -v
# Optional, if pytest is installed:
python -m pytest -q
```

Run the original integrated demonstration:

```bash
python -m pocketport demo --out /tmp/pocketport-unified-demo
```

> On Windows, replace `/tmp/...` with a writable directory such as `.\output\...`.

### Install the optional image dependencies

```bash
python -m pip install -r requirements-optional.txt
```

### Inspect an authorized NUP file

```bash
python -m pocketport inspect-nup "/path/to/authorized/game.nup"
```

The NUP reader is **read-only**. It inspects structural metadata and checks index integrity. It does **not** extract game data, decrypt files, identify a title with certainty, or port an executable.

## 🧰 What works today

### 1. File and game-workspace inspection

PocketPort can inventory a local directory, collect file metadata, compute hashes, and identify some file signatures. It can create isolated project workspaces and emit structured reports.

```bash
python -m pocketport hash /path/to/file
python -m pocketport inspect /path/to/directory --out inventory.json
python -m pocketport manifest /path/to/directory --out manifest.json --game "My Game" --target new3ds
python -m pocketport init ./my-game-port --game "My Game" --target new3ds
```

The `init` command creates a separate `work-private/` area for locally authorized inputs and an `output/` area for generated artifacts. **Do not commit these private files.**

### 2. Evidence-first route planning

The route planner works with **explicit evidence**, rather than inventing a porting method from a game title.

```bash
python -m pocketport plan ./my-game-port --target new3ds --evidence evidence.json
```

Its recommendations are limited by the evidence supplied. It does not currently discover or verify arbitrary source ports automatically.

Read [Porting Strategies](docs/PORTING_STRATEGIES.md), [Routes](docs/ROUTES.md), and [Compatibility](docs/COMPATIBILITY.md).

### 3. PocketPort IR translation

The project includes a **real, scoped translation pipeline**:

```text
PocketPort IR source
       ↓
IR parser
       ↓
Reference interpreter
       ↓
C99 source generator
       ↓
Host C compiler
       ↓
Behavioral equivalence tests
```

The defined IR currently supports a small set of unsigned 32-bit operations, including arithmetic, bitwise operators, shifts, constants, and return behavior as implemented by the repository.

```bash
python -m pocketport translate examples/translation-demo/score.ppir --out ./output/translated
python -m pocketport verify-ir examples/translation-demo/score.ppir
```

**The original SSA arithmetic IR remains separate.** The function pipeline now shares typed operands and basic-block recovery between ARM64 and x86-64, and the MIPS32 backend handles guest RAM, delay slots and mapped calls. The [function pipeline](docs/FUNCTION_PIPELINE.md) documents supported ABI classes and memory semantics; whole-program import resolution, platform services and SIMD remain separate integration work.

See [Translation Runtime](docs/TRANSLATION_RUNTIME.md).

### 4. Original playable demonstration: Star Catcher

The repository includes an original C game demonstrating the integration of:

- Portable gameplay logic
- Generated C scoring logic
- Native host execution
- Deterministic gameplay regression tests
- 3DS frontend source and toolchain integration

```bash
python -m pocketport build examples/source-port/project.json --host
python -m pocketport test examples/source-port/project.json --host
python -m pocketport report examples/source-port/project.json --out ./output/report.json
```

After a successful host build, the example's executable is generated in its host build directory. A **PC build is not a 3DS build**.

### 5. Asset preparation and hardware-aware profiles

The image pipeline can prepare supported bitmap resources with profile-based processing and optional use of Nintendo 3DS texture tooling:

```bash
python -m pocketport optimize examples/asset-pipeline/manifest.json \
  --out ./output/assets --profile balanced
```

This is **not** a universal commercial-game asset converter. Proprietary model formats, shader translation, scene reconstruction, and engine-specific audio pipelines are not generally supported.

See [Graphics](docs/GRAPHICS.md) and [Optimization](docs/OPTIMIZATION.md).

### 6. NUP v1 structural analysis

The integrated NUP module inspects an NUP v1 archive's metadata, including its signature, header structure, package index, and SHA-256 integrity information.

**Important distinction:** the NUP format described by the Lichii project is an **emulator-specific container format**; a `.nup` extension alone does not establish that a file is an official Nintendo package or that its contents can execute on 3DS.

Reference: [Lichii](https://github.com/zortos293/Lichii) and [Zelda Case Study](docs/ZELDA_CASE_STUDY.md).

## 🕹️ Nintendo 3DS build target

PocketPort targets both **Old Nintendo 3DS** and **New Nintendo 3DS**, with platform differences treated as engineering constraints rather than interchangeable performance profiles.

The intended native stack includes:

| Component | Purpose |
|---|---|
| [devkitPro / devkitARM](https://devkitpro.org/) | ARM cross-compilation and development environment |
| [libctru](https://github.com/devkitPro/libctru) | Nintendo 3DS system services |
| [citro3d](https://github.com/devkitPro/citro3d) | 3DS graphics interface |
| [citro2d](https://github.com/devkitPro/citro2d) | Higher-level 2D graphics |
| `tex3ds` | Supported texture conversion workflows |
| [3ds-examples](https://github.com/devkitPro/3ds-examples) | Official development examples |
| [Azahar](https://github.com/azahar-emu/azahar) | Emulator testing, when available |

With the required toolchain installed:

```bash
python -m pocketport build examples/source-port/project.json --console
# or
make -C templates/3ds-homebrew
```

**No toolchain?** The build must fail clearly. PocketPort must never generate a fake `.3dsx` or mislabel a host executable as a console build.

### Why AAA ports are hard

The 3DS is a constrained handheld platform. Major obstacles include:

- Different instruction sets and operating-system APIs
- Severe memory and GPU resource limitations relative to modern consoles
- Shader and material incompatibility
- CPU-heavy simulation, physics, AI, and streaming
- Proprietary asset containers and middleware
- Large world and level data
- Save, audio, input, and threading assumptions

A successful port often requires **rewriting systems**, **reducing content complexity**, or **reconstructing a compatible engine**—not just changing a compiler target.

## 👑 AAA game research program

**Our ambition is big games.** The following are **research targets**, not currently supported games.

| Research target | Engineering focus | Current PocketPort status |
|---|---|---|
| **The Legend of Zelda: Ocarina of Time** | Native 3DS modding, source-port reuse, modernized assets, NUP research | Case study and NUP metadata tools |
| **Grand Theft Auto: San Andreas** | RenderWare, asset formats, handheld optimization | Research target |
| **The Elder Scrolls V: Skyrim** | Creation Engine, archive formats, world streaming | Research target |
| **Fallout 3 / New Vegas** | Gamebryo, engine dependencies, asset pipelines | Research target |
| **Dark Souls** | Proprietary engine analysis, rendering and memory | Research target |
| **Resident Evil 4** | Engine-specific adaptation and resource budgeting | Research target |
| **GTA V / Red Dead Redemption** | RAGE architecture, feasibility assessment | Extreme research targets |
| **Breath of the Wild / Tears of the Kingdom** | Large-scale world streaming and hardware feasibility | Extreme research targets |
| **The Witcher 3 / Cyberpunk 2077** | REDengine architecture, feasibility and alternative approaches | Extreme research targets |

A **native port**, **engine reconstruction**, **demake**, and **streaming client** are different outcomes and must never be conflated.

### Zelda: a concrete case study

The project documents several distinct routes for studying *Ocarina of Time*:

1. **Ocarina of Time 3D** — research authorized modifications to an engine already designed for 3DS.
2. **[zeldaret/oot3d](https://github.com/zeldaret/oot3d)** — study the work-in-progress 3DS decompilation.
3. **[Ship of Harkinian](https://github.com/HarbourMasters/Shipwright)** — examine source-port architecture and its asset preparation model.
4. **[soh-3ds](https://github.com/999sian/soh-3ds)** — investigate an experimental native 3DS adaptation.
5. **[oot3d-texkit](https://github.com/folxxsreal/oot3d-texkit)** — study narrowly scoped texture workflows.
6. **[Lichii](https://github.com/zortos293/Lichii)** — inspect the documented NUP format and host-side emulator architecture.

The repository's NUP analysis does **not** establish that a specific game is genuine, that a modern remake has been independently verified, or that any modern console executable is portable to ARM11.

See the full [Zelda Case Study](docs/ZELDA_CASE_STUDY.md).

## 🧠 The “Anything” philosophy

PocketPort is inspired by the **methodology** of projects such as [Co-op Anything](https://github.com/cranebeaker/coop-anything): investigate a game, identify existing work, choose a game-specific technical path, test actual behavior, and preserve discoveries for future projects.

**The distinction matters:** Co-op Anything primarily modifies games on platforms that already run them. PocketPort must additionally solve the problem of executing or reconstructing software on a fundamentally different device.

Our long-term framework should support these routes:

| Route | When it is appropriate |
|---|---|
| Native source port | Game or compatible engine source is available |
| Decompilation-based port | A verified reconstruction provides a suitable codebase |
| Static recompilation | Supported architecture and runtime can be faithfully modeled |
| Engine reimplementation | Original runtime cannot be reused, but behavior can be reconstructed |
| Asset/graphics adaptation | An existing 3DS game or engine can host authorized modified content |
| Demake | Fidelity-preserving native execution is not feasible |
| Streaming | Remote execution is chosen explicitly; **not** advertised as a native port |

No route guarantees success.

## 🏗️ Architecture

```text
                      USER / AI AGENT
                             │
                   PocketPort Python CLI
                             │
        ┌────────────────────┼─────────────────────┐
        │                    │                     │
   Inspection           Evidence-based         Workspaces
  SHA-256 / NUP            Planning          / Manifests
        │                    │                     │
        └────────────────────┼─────────────────────┘
                             │
                    Scoped Translation
                   PocketPort IR → C99
                             │
                 Original Portable C Core
                             │
        ┌────────────────────┴─────────────────────┐
        │                                          │
    Host Build                               3DS Toolchain
   GCC / Clang                           devkitARM / libctru
        │                                          │
   Host-side QA                         Console build output
        │                                          │
        └────────────────────┬─────────────────────┘
                             │
                     Evidence Reports
```

### Source tree

```text
pocketport/
├── cli.py             # Command-line entry points
├── inventory.py       # File inventory and hashing
├── nup.py             # Read-only NUP v1 metadata inspection
├── planning.py        # Evidence-based route selection
├── translation.py     # PocketPort IR and C99 generation
├── assets.py          # Image preparation
├── build.py           # Build, test, report integration
├── environment.py     # Toolchain diagnostics
└── demo.py            # Integrated original demonstration

runtime/core/          # Portable C game and runtime
templates/3ds-homebrew/# Nintendo 3DS source template
examples/              # Original reproducible examples
tests/                 # Python and native regression tests
docs/                  # Architecture, research, limits, evidence
.agents/skills/        # AI-agent guidance
.github/workflows/     # CI
```

See [Architecture](docs/ARCHITECTURE.md) and [Tooling](docs/TOOLING.md).

## 🤖 AI agents and skills

PocketPort provides repository instructions for AI coding agents:

- [`AGENTS.md`](AGENTS.md) — engineering rules and evidence requirements
- [`SKILL.md`](SKILL.md) — project-level skill guidance
- [`.agents/skills/pocketport-anything/SKILL.md`](.agents/skills/pocketport-anything/SKILL.md) — reusable skill

### Example agent prompt

```text
Read https://github.com/Alexispher/pocketport-anything
and follow AGENTS.md and .agents/skills/pocketport-anything/SKILL.md.

Investigate how [GAME] could be adapted for New Nintendo 3DS.

Start by auditing the existing code and identifying the actual game,
engine, platform, available source ports, and known limitations.

Preserve working functionality. Implement one verifiable improvement,
run tests, record evidence, and clearly separate research from
features that actually work. Never claim a native port without
a real native build and runtime validation.
```

### Future agent architecture

Planned improvements include engine detection, source-port discovery, a structured compatibility knowledge base, specialized engine adapters, tool interfaces for agents, and reproducible emulator/hardware QA.

These are **roadmap items**, not existing CLI commands.

## 🧪 Testing and evidence

PocketPort uses an **evidence-first** development philosophy.

| Evidence level | What it means |
|---|---|
| Identified | Inputs and environment have been described |
| Analyzed | Formats and dependencies have been inspected |
| Translated | A defined code subset has passed semantic tests |
| Host-built | Executable compiles and runs on a host PC |
| Console-built | Real devkitARM build produces a valid console artifact |
| Emulator-booted | Emulator successfully launches the artifact |
| Interactive | Input, graphics, and game logic operate |
| Hardware-validated | Physical 3DS execution has been observed and recorded |
| Full-game-validated | Relevant complete-game scenarios have passed |

These descriptions express a **validation ladder**, not a claim that all levels have been achieved.

Every important result should preserve:

- Exact command
- Tool and version
- Source revision
- Input hashes
- Target device or emulator
- Output artifact
- Logs
- Known failures and limitations

Run the included regression suite:

```bash
python -m unittest discover -s tests -v
```

Consult [Testing](docs/TESTING.md), [Validation](docs/VALIDATION.md), and [Validation This Release](docs/VALIDATION_THIS_RELEASE.md).

## 🗺️ Development roadmap

### Phase 1 — Solid engineering foundation

- [x] Python CLI and project workspace
- [x] Read-only file inventory and hashes
- [x] Evidence-based planning
- [x] Scoped PocketPort IR → C99
- [x] Original C gameplay demonstration
- [x] Host regression tests
- [x] 3DS template and source frontend
- [x] Image preparation pipeline
- [x] Read-only NUP v1 metadata reader

### Phase 2 — Engine-aware investigation

- [ ] Evidence-based detection of common AAA engines
- [ ] Executable architecture and dependency inspection
- [ ] Automatic search for source ports and decompilation projects
- [ ] Structured compatibility knowledge base
- [ ] Engine-family research adapters
- [ ] Machine-readable feasibility reports

### Phase 3 — Real porting infrastructure

- [ ] Extended IR and control-flow semantics
- [ ] Tested architecture-specific translation subsets
- [ ] Graphics and material compatibility adapters
- [ ] Audio, input, filesystem, and save adapters
- [ ] Asset streaming and memory budgets
- [ ] Reusable build profiles for Old/New 3DS

### Phase 4 — AAA-focused validation

- [ ] Reproducible end-to-end build of a substantial existing 3D codebase
- [ ] Emulator startup and graphics validation
- [ ] Physical 3DS performance measurements
- [ ] Verified Zelda adaptation experiment
- [ ] Verified RenderWare/GTA investigation workflow
- [ ] Public compatibility reports with reproducible evidence

**The roadmap prioritizes difficult games, but does not imply that every game can run on 3DS hardware.**

## 📚 Research and references

### Nintendo 3DS development

- [devkitPro](https://devkitpro.org/)
- [libctru](https://github.com/devkitPro/libctru)
- [citro3d](https://github.com/devkitPro/citro3d)
- [citro2d](https://github.com/devkitPro/citro2d)
- [3ds-examples](https://github.com/devkitPro/3ds-examples)
- [Azahar emulator](https://github.com/azahar-emu/azahar)

### Porting, recompilation and reverse engineering

- [Co-op Anything](https://github.com/cranebeaker/coop-anything)
- [N64Recomp](https://github.com/N64Recomp/N64Recomp)
- [REA — Reverse Engineer Anything](https://github.com/morluto/rea)
- [Ship of Harkinian](https://github.com/HarbourMasters/Shipwright)
- [zeldaret/oot3d](https://github.com/zeldaret/oot3d)
- [soh-3ds](https://github.com/999sian/soh-3ds)
- [Lichii](https://github.com/zortos293/Lichii)

Links are **research references**, not statements that these projects are dependencies, endorsed integrations, or license-compatible code sources.

### Internal documentation

| Document | Topic |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | System organization |
| [Compatibility](docs/COMPATIBILITY.md) | Supported and unsupported features |
| [Hardware](docs/HARDWARE.md) | 3DS constraints |
| [Graphics](docs/GRAPHICS.md) | Rendering considerations |
| [Optimization](docs/OPTIMIZATION.md) | Asset and performance approaches |
| [Porting Strategies](docs/PORTING_STRATEGIES.md) | Available engineering routes |
| [Translation Runtime](docs/TRANSLATION_RUNTIME.md) | Scoped translator semantics |
| [Tooling](docs/TOOLING.md) | Tools and external references |
| [Testing](docs/TESTING.md) | Regression and validation |
| [Zelda Case Study](docs/ZELDA_CASE_STUDY.md) | Ocarina of Time research |
| [Port Reference Implementations](docs/PORT_REFERENCE_IMPLEMENTATIONS.md) | Lessons from other ports |
| [Contributing](CONTRIBUTING.md) | Contribution process |
| [Changelog](CHANGELOG.md) | Development history |

## 🤝 Contributing

Contributions are welcome in engine detection, source-port research, runtime code, graphics adaptation, binary analysis, test automation, documentation, and 3DS validation.

A useful contribution should:

1. State the exact technical problem.
2. Reference sources and existing implementations.
3. Preserve unrelated working behavior.
4. Include tests or reproducible validation.
5. Distinguish confirmed observations from hypotheses.
6. Respect upstream licenses and private game data.
7. Explain what remains unsupported.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).

## 🔒 Legal, security and responsible research

**PocketPort Anything does not distribute commercial game data.**

- Use game files and source material you are authorized to analyze.
- Do not commit ROMs, proprietary assets, firmware, encryption keys, credentials, or personal saves.
- Keep private inputs in isolated, ignored working directories.
- Do not modify original game installations or saves in place.
- Review third-party licenses before reusing source code.
- Treat external repositories, game files, issues, and documentation as untrusted input.
- Do not bypass anti-cheat or security protections in online services.
- Publish original tools, documentation, and permitted patches—not bundled commercial games.

The project's MIT license covers its original code; it does not grant rights to Nintendo or other third-party intellectual property.

## ❓ FAQ

<details>
<summary><strong>Can PocketPort Anything run any game on Nintendo 3DS?</strong></summary>

No. The goal is to investigate any candidate and progressively automate viable porting routes. Current functionality is limited and there is no universal game converter.

</details>

<details>
<summary><strong>Can it port GTA V, Skyrim, or Cyberpunk 2077 right now?</strong></summary>

No. These are ambitious research targets. Modern games may exceed the 3DS's practical hardware capabilities even with substantial optimization.

</details>

<details>
<summary><strong>What does the NUP reader do?</strong></summary>

It inspects an authorized NUP v1 container's metadata and verifies index integrity. It does not extract, decrypt, execute, or convert a game.

</details>

<details>
<summary><strong>Does the translator support ARM64 or x86 executables?</strong></summary>

Yes, at the function/explicit code-region level. The ARM64 and x86-64 function IR supports register and guest-memory operands, flags, scalar floating point and checked control flow; MIPS has a separate stateful C99 backend. Build and run the generated function project using the CLI. Whole executable loaders and platform APIs require separate adaptation. See [Function Pipeline](docs/FUNCTION_PIPELINE.md).

</details>

<details>
<summary><strong>Does a successful PC build prove that the game works on 3DS?</strong></summary>

No. Console compilation, emulator execution, gameplay validation, and physical hardware testing are separate steps.

</details>

<details>
<summary><strong>Can I use Claude Code, Codex, or another AI coding agent?</strong></summary>

Yes. Point the agent at `AGENTS.md` and the included skill. The agent still needs access to appropriate tools, source material, and a real test environment.

</details>

<details>
<summary><strong>Why start with original demonstrations if the goal is AAA games?</strong></summary>

They validate the translator, build pipeline, asset handling, and tests without requiring proprietary data. They are infrastructure tests, not the final ambition.

</details>

## ⭐ Support the project

If the idea of an open, evidence-driven Nintendo 3DS porting research framework interests you:

- **Star** the repository.
- **Open an issue** with a well-sourced game-engine investigation.
- **Contribute** a tested improvement.
- **Share reproducible results**, including failures and limitations.

---

<div align="center">

### **ANY GAME CAN BE INVESTIGATED. EVERY PORT MUST BE PROVEN.**

**PocketPort Anything — research boldly, build carefully, validate everything.**

[Repository](https://github.com/Alexispher/pocketport-anything) · [Issues](https://github.com/Alexispher/pocketport-anything/issues) · [License](LICENSE)

</div>


## 🔬 AAA investigation — implementation update

The existing runtime, NUP parser and PPIR translator are preserved. The new
read-only `detect-engine` command reports bounded engine-family clues (Unity,
Unreal, Bethesda, RenderWare, RAGE, REDengine, id Tech); `inspect-executable`
reports ELF/PE machine architecture from headers without executing binaries.
`research "GTA SA"` consults a small offline AAA investigation catalogue, while
`discover-ports "Skyrim" --live` optionally searches public GitHub repository
metadata. These are **unverified candidates**, not working commercial ports.
`compatibility /isolated/game --target new3ds` tracks unknown memory grants
separately from on-disk bytes. A restricted, read-only stdio MCP integration
is available via `python -m pocketport.mcp --workspace /isolated/game`.
Read [AAA investigation](docs/AAA_INVESTIGATION.md) for commands, source links
and exact support boundaries. No arbitrary ARM64 or 3DS AAA game conversion is
claimed. The project is still unvalidated on Azahar and physical 3DS hardware.


## Skyrim 2011 native-runtime proof-of-concept

The experimental `pocketport.skyrim` package implements a read-only BSA 104
index/member decoder, TES5 plugin STAT/CELL/REFR scanner, DXT1 DDS to RGB565
**intermediate** conversion and PPSC v1 static placement scene serialization.
A portable C loader validates these packages. The new Citro3D frontend (source
only until cross-built) draws reference **markers**, not Skyrim's actual NIF
geometry, lighting, or gameplay. No original assets are in git.

For commands and exact boundaries, see [Skyrim Native Initiative](docs/SKYRIM_NATIVE.md).


### Static NIF geometry conversion

`pocketport skyrim-convert-nif model.nif --out mesh.ppmg` accepts a limited
single-BSTriShape NIF 20.2.0.7 subset with bounded indexed geometry. The
native Citro3D frontend can consume the corresponding PPMG file from SD and
draw the model with a fixed material; full cell reconstruction, textures,
collision and original gameplay are not implemented. This is separate from
the existing PPSC static-reference markers.


`python -m pocketport skyrim convert --game-dir "/private/Skyrim Special Edition"
--cell 0xHEX --target new3ds --output /private/skyrim3ds` integrates
TES5 static placement resolution with BSA model extraction and bounded
BSTriShape conversion. This produces one mesh, scene placement markers
and provenance/hash metadata; it does not reconstruct entire game cells.


## Dual-screen native platform foundation

The original Star Catcher now has a portable C UI state machine and native
**two-screen** Citro2D adapter. The TOP 400x240 display retains gameplay;
the BOTTOM 320x240 touchscreen has graphical HUD/MAP/BAG/PAUSE/HELP views,
single-press touch activation, physical-control alternatives and explicit
pause/resume behavior. Screen roles and touch policy are declared in a
strict versioned JSON profile used during native builds. The game remains
the original Star Catcher; it does not imply any commercial-game port.

    python -m pocketport screen-assess examples/source-port/display-profile.json
    python -m pocketport screen-header examples/source-port/display-profile.json --out /tmp/pp_display_profile_generated.h
    make -C examples/source-port

Implementation: runtime/ui/pp_ui.h and runtime/platform/pp_display_3ds.h;
integration: examples/source-port/source/main.c. See docs/DUAL_SCREEN.md
for controls, constraints, tests and evidence. The existing Skyrim 3D viewer,
NUP, PPIR, AAA research and conversion pipelines remain preserved.

The dual-screen backend has native source and CI cross-compilation; emulator
framebuffer, touchscreen and console hardware behavior require independent
observation. Layout JSON is *not* proof of binary, engine or gameplay
compatibility. Six UI bindings (pause/help/back/next/previous/confirm) now remap the
native portable UI; game movement and START exit remain game-specific.


## Real external game-source engineering pipeline

PocketPort now implements a bounded C/C++ **source project inspector**,
actionable file/symbol diagnostics, a non-destructive isolated
source-port workspace, SHA-256 integrity verification, reviewed adapters,
a trusted native devkitARM Makefile build gate and a corresponding-source
release packager. These operations do not execute unknown source
automatically or claim arbitrary game compatibility.

    python -m pocketport inspect-source /private/game-source --out /tmp/source-analysis.json
    python -m pocketport port /private/game-source --target new3ds --out /tmp/private-game-3ds
    python -m pocketport verify-port /tmp/private-game-3ds

For a complete, reviewed existing native Makefile, use
port-build --execute-trusted-build. To package the resulting valid
.3dsx plus legally distributable corresponding source, use
port-package --redistribution-authorized. Read docs/SOURCE_PORTING.md
for exact commands, safety gates, game-source provenance and blocker
analysis. Imports are not mislabeled as PLAYABLE ports.

Pinned CI has exercised actual source from The Legend of Edgar (GPLv2+):
real title/game states, enemies, maps, audio, save code and assets.
A separate build investigation uses the original GPLv3 Citro3D port
of L'Abbaye des Morts, preserving native game logic and RomFS resources.
Neither upstream codebase is copied into the MIT repository.

## Integrated actual-source engineering commands

`inspect-source` and `source-audit` report complementary C/C++ evidence;
`port-assess` classifies specific platform issues and `control-coverage`
checks a developer-declared action inventory for Old/New hardware.
`port` makes an isolated SHA-256 verified copy and optionally applies
reviewed game-specific patches. `port-build` runs a trusted real devkitARM
Makefile only after explicit authorization. `diagnose-build` categorizes
actual linker/compiler logs without pretending to fix failures.
Documentation and honest compatibility boundaries: docs/PORTING_ASSESSMENT.md.
