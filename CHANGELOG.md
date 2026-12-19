# Changelog

## Unreleased — Neutral engineering targets

- Consolidate the active native targets around translated functions, PSX/MIPS LZ4, Frontier, graphics and performance.
- Preserve generated C integration with a neutral chained-call harness, generic PPMG codec, DDS conversion, native mesh reader, LOD and LZ4 tests.
- Split engineering milestones from target-specific compatibility and historical release evidence.

## 0.6.0 — 2026-12-19 — Native Function Pipeline

- Shared AArch64/x86-64 typed function IR, CFG, memory, scalar arithmetic/FPU, flags, ABI register/stack integer arguments, direct calls and checked indirect dispatch.
- MIPS32 O32-oriented profile with HI/LO, likely branches, finite scalar COP1, endian-aware RAM and explicit relocations; existing R3000A/PS1 ABI retained.
- Raw LZ4 native decoding and MIPS32 LZ4 benchmark; bounded pack range reads and LOD/meshoptimizer adapter.
- PICA200 texture packing, linear vertex pools, ordered material batches, configurable native controls, textured scene and dual-screen HUD.
- Region arenas, generation-safe fixed pools, compressed asset streaming, LOD selection, Core 1 paired workload and timing/memory CSV rings.
- CLI function projects and host/devkitARM builds, manifests and SHA-256; original game scoring smoke and Azahar workflow.
- Local 302-test regression gate; hardware certification: UNVERIFIED_ON_HW. CI build and emulator evidence is recorded independently.

## Scene Integrity & Port Parity — 2026-12-19

- Add local pack ABI, required asset, format/header, file size and SHA-256 audit with explicit engine-owned contract; fail closed on invalid paths or missing data.
- Add original allocation-free C99 scene activation gate with stale-generation rejection, sticky failure, cancellation and explicit old-consumer readiness. Integrate into existing native performance fixture.
- Add deterministic semantic event parity comparison and original fixture/CLI regression; no automatic game-specific repairs or physical hardware claims.

## Gameplay Session Diagnostics — 2026-12-17

- Add read-only perf-session for repeated workload cycles, memory trends, effect/entity timings, render scale and explicit suspend/resume latency. Include regression fixtures and integration guidance; no device speedup or automatic fixes claimed.

## Game Developer Toolkit — 2026-12-16

- Add original bounded world residency planning and optional entity scheduling, native fixture integration and host negative contracts. No game-specific compatibility or hardware speedup claimed.

## Native Reconstruction — 2026-12-16

- Add trusted local DarkSouls3DS build/verify adapter, artifact hash, synthetic contract test and attribution. No upstream source or game assets imported; real upstream execution pending.

## Community Integration — 2026-12-16 (PR #20)

- Add real emulator CI gate for the owned performance benchmark using MCP-Azahar 0.1.1, debug marker and screenshot evidence; execution pending.

- Add 13-tool catalog, attribution, metadata inspection, trusted PSX2CTR recipe, MCP-Azahar sequence adapter, Luma remote snapshot adapter, RT64 CMake build orchestration and bounded stereo geometry.
- Previous PSX2CTR adapter commit passed host/native CI; new QA contract tests and real external sessions require separate validation.


## 0.5.0 follow-up — Performance Engineering (2026-12-15)

- Add external port bottleneck catalogue (15 game cases in the initial survey), stage-level telemetry triage, matched-phase comparison, explicit FSM C99 dispatch, adjacent draw-range merging and bounded prefetch planning; host tests included, actual game integration and hardware profiling pending.

- Performance follow-up: exact static PPMG compaction, explicit texture payload budgeting, conservative AABB visibility and SNES research profile; add Mario Kart 64 and Zelda3 precedents. Device speedups are not measured.

- PR #18 merged after 237/237 host tests, three helper checks and native 3DSX packaging succeeded ([CI](https://github.com/Alexispher/pocketport-anything/actions/runs/49625463648)).

## 0.5.0 — 2026-12-15 — Universal Frontier

- Add 21 bidirectional platform investigation profiles and eight executable/container mappers.
- Add scoped PPC32/PPC64, ARM32/ARM64, x86/x64, SM83 and Thumb C99 lifters, including selected flag and big-endian RAM operations.
- Add RAGE archive metadata, private asset inventory, OBJ-to-PPMG conversion and GTA IV/V research entries.
- Add original multi-ISA fixture and native 3DSX build.
- Verified 220/220 host tests and nine fixture checks; native devkitARM builds succeeded in CI run 49617076590.
- Emulator and physical hardware execution, commercial gameplay and full system backends remain unverified.
- Merge PR #16; synchronize README, Python package metadata and MCP server version.
- Merge PR #17: integrated investigation, persistent attempt journal, proof readiness gate and six read-only MCP tools; 224/224 host tests and native build passed (49618594867).
- Add the REA + PPA port/demake engineering manual and machine-readable externally reported port precedents. No new game compatibility or automatic router is claimed.

- Add external-first recompilation policy and private ZIP recipe adapter/examples for XenonRecomp, N64Recomp and ps3recomp; 227/227 host tests passed, including three synthetic adapter contract tests (CI 49619889672); real upstream integration pending.

## 0.4.6 — 2026-12-14

- Add trusted resumable local file conversion recipes with tool/input fingerprints, output integrity, staged cache publication and dependency reuse.
- Add executable FFmpeg/tex3ds media example and external tool research guide.
- Eight focused host tests passed locally, including real FFmpeg.
- Full CI: 198/198 tests, actual FFmpeg and tex3ds recipe CLI/cache reuse, PS1 host fixture, and native devkitARM 3DSX build passed (run 49448895977).


## 0.4.5 — 2026-12-14

- Integrate guest-address static MIPS dispatch, aligned PS1 RAM mirrors, scratchpad and fail-closed I/O callbacks.
- Add reference 4/8-bit CLUT and direct texture sampling plus STP/modulation/blending/mask pixel math.
- Add owned PS-X EXE to C99 benchmark, CLI entry points, native Makefile and full regression/native CI workflow.
- Four new tests and 19 locally available prior tests passed; two ARM11 object builds passed.
- Full CI: 190/190 host tests, actual CLI smoke test, devkitARM 16.1.0 link with libctru/Citro3D, 3DSX packaging and artifact upload passed. See run 49447797887 and the integration guide for hashes. Native GPU integration, emulator/hardware execution and game compatibility remain unverified.


## 0.4.4 — 2026-12-14

- Add scoped MIPS-I RAM-aware lifting with aligned loads/stores, delayed load cancellation and resumable branches.
- Add PS1 GP0 polygon and individual texel decoding primitives.
- Eight new and four previous focused tests passed; generated code and decoder compiled to ARM11-targeted objects with Clang.
- Full regression, CLI integration, actual SDK linking and game/device validation remain outstanding.


## 0.4.3 — 2026-12-14

- Add bounded register-only MIPS-I machine instruction to C99 lifter, local branches and delay slots.
- Add validated portable triangle expansion and experimental Citro3D material/triangle adapter.
- Four focused host tests passed; native SDK adapter, CLI execution, full regression and game/device tests remain outstanding.


## 0.4.2 — 2026-12-14

- Add original C99 fixed-tick accounting with bounded work and retained simulation debt.
- Add original C99 fixed-capacity pinned LRU resource cache with caller-owned storage.
- Add native fixture and unittest wrapper; focused host checks passed, including a UBSan C run.
- Document AAA field failure responses, runtime integration and validation gates.
- Full repository regression, console build, actual game integration and device testing remain outstanding.


## 0.4.1 — 2026-12-14

- Add bounded PS-X EXE, N64 byte-order and DOL header inspection with four passing synthetic host tests.
- Add inspect-legacy CLI integration and architecture-specific backend research guide.
- Expand field failure and regression acceptance criteria.
- Full regression, CLI execution and console validation remain unperformed.


## 0.4.0 — 2026-12-14

- Add deterministic resource pack builder, content deduplication and host SHA-256/CRC32 verification.
- Add portable C99 bounded selective reader with CRC32 checks and caller-owned memory.
- Add scene/transition residency estimation for heap, linear, VRAM and shared application memory.
- Integrate three CLI commands and expand resource/performance guidance.
- Synchronize package and Python module version metadata.
- Seven new host tests passed; full repository regression, console cross-build and device validation not performed.


## 0.2.0 — 2026-11-11

- Audited the actual public GitHub baseline: only README, MIT LICENSE and `.gitignore` were present. Retained the project's identity and license.
- Added an evidence-first Python CLI (workspace, hashes, inventory, planning, environment, build, test, report and original unified demonstration).
- Added a genuine, narrow PocketPort IR v1 parser/interpreter and C99 translator; compared generated compiled host code with reference semantics.
- Implemented an original source integration with host execution and native frontend; linked generated scoring code with shared C game/runtime modules.
- Added portable memory budget accounting, input mapping and relative asset path guards.
- Added Pillow-based image preparation, quality profiles, explicit unsupported formats and optional real tex3ds conversion.
- Added original 3DS rendering/input/RomFS template, 24 host regression tests and a GitHub Actions host CI workflow.
- Added engineering agent instructions, a reusable skill, platform compatibility/research documentation and Zelda case study.
- No devkitARM, Azahar or real 3DS build has been claimed in this release; these dependencies were unavailable in the implementation environment.
