<div align="center">

# PocketPort Anything

### Investigate anything. Engineer the port. Prove it runs.

**Open-source systems engineering for native Nintendo 3DS ports.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Target: Nintendo 3DS](https://img.shields.io/badge/Target-Nintendo%203DS-e60012)](docs/HARDWARE.md)
[![GitHub Actions](https://github.com/Alexispher/pocketport-anything/actions/workflows/tests.yml/badge.svg)](https://github.com/Alexispher/pocketport-anything/actions/workflows/tests.yml)

**[Engineering Readiness](#engineering-readiness) · [Compatibility](#game--target-compatibility) · [Quick Start](#quick-start) · [Architecture](#architecture) · [Documentation](#documentation) · [Releases](https://github.com/Alexispher/pocketport-anything/releases)**

</div>

> [!NOTE]
> **A modular Nintendo 3DS porting, static recompilation, and performance-engineering toolkit.**
> PocketPort Anything translates supported ARM64, x86-64, and MIPS32 machine-code regions into portable C99, pairs them with explicit guest memory, Citro3D dual-screen rendering, Core 1 offloading, and meshoptimizer LOD pipelines, and builds native `.3dsx` executables with `devkitARM`.
>
> **Current status:** the published [v0.6.0](https://github.com/Alexispher/pocketport-anything/releases/tag/v0.6.0) release shipped eight compiled `.3dsx` binaries and 302/302 passing host regression tests, with automated Azahar checks for the translated function projects and native graphics/performance benchmarks. The active main branch passes 268/268 host regression tests after target consolidation and focuses on executable coverage and physical 3DS benchmarks. This is a native porting toolchain, not a black-box emulator or one-click converter.

<!-- BEGIN DEVELOPMENT PROGRESS -->
## Engineering Readiness

**72% engineering readiness** · 36/50 tracked milestones.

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

[Milestone breakdown and evidence](docs/DEVELOPMENT_PROGRESS.md).
<!-- END DEVELOPMENT PROGRESS -->

## Game & Target Compatibility

Verification is recorded by target and evidence type. The archived v0.6.0 release is unchanged; the following is the active target matrix.

| Target | Type | Status | Evidence |
| :--- | :--- | :--- | :--- |
| Frontier | Native multi-ISA benchmark | **Verified in Azahar** | Nine host reference checks; native PASS marker |
| PSX MIPS + LZ4 | Native recompilation fixture | **Verified in Azahar** | R3000A return 42 and MIPS32 LZ4 PASS; native PASS marker |
| `function-arm64` | AAPCS64 translated C99 | **Verified in Azahar** | Differential host tests; native function return |
| `function-x86-64` | System V / Win64 C99 lifter | **Verified in Azahar** | Differential host tests; native function return |
| `function-mips32` | O32 translated C99 | **Verified in Azahar** | Differential host tests; native function return |
| `graphics` | Citro3D textured scene and HUD | **Verified in Azahar** | Native build, smoke and dual-screen capture |
| `performance` | Runtime and Core 1 benchmark | **Verified in Azahar** | Native build, runtime checks and input smoke |
| Commercial games and platform profiles | Source research / recompilation routes | **Research / Planned** | [Platform matrix](docs/UNIVERSAL_FRONTIER.md) and [port precedents](docs/MAKE_A_PORT_POSSIBLE.md) |

**Physical 3DS:** Hardware pending (`UNVERIFIED_ON_HW`) for the active native targets. [Active CI evidence](https://github.com/Alexispher/pocketport-anything/actions/runs/50490025734) · [Current workflow](https://github.com/Alexispher/pocketport-anything/actions/workflows/tests.yml).

## What works today

| Subsystem | Implemented capability |
| :--- | :--- |
| **Source engineering** | Read-only source audits, route selection, isolated import, hash verification, reviewed source adapters and trusted native builds |
| **Static recompilation** | Typed ARM64/x86-64 IR, basic blocks, scalar ALU/FPU, flags, guest memory, direct and indirect branches/calls; separate MIPS32 and R3000A profiles |
| **Executable analysis** | ELF, PE, DOL, 3DSX, XBE, NSO, NRO and PBP mapping; bounded code extraction; PS-X EXE and N64 identification |
| **Asset processing** | PNG preparation, DDS BC1/BC3 conversion, tex3ds and FFmpeg recipes, portable PPMG geometry, meshoptimizer visual LOD, LZ4 and indexed resource packs |
| **Runtime** | Budgeted arenas and pools, generation-safe scene gate, cache and streaming, world residency, distance-staggered entity scheduling |
| **Native graphics / input** | Citro3D/PICA200, Morton-packed RGBA8, linear vertex buffers, ordered material batches, separate screen render targets, configurable physical/touch/gyro controls |
| **Performance** | Core 1 worker lifecycle, telemetry and memory rings, frame/session diagnostics, draw consolidation, prefetch planning and visibility |
| **Delivery** | Hashed C99 project generation, real host/devkitARM builds, 3DSX artifacts, Azahar verification and evidence logs |

## Quick Start

Requires Python 3.10+ and a host C compiler. Install devkitPro/devkitARM with libctru, Citro3D and the 3DS tools for native delivery.

```sh
git clone https://github.com/Alexispher/pocketport-anything.git
cd pocketport-anything
python -m pip install -e . -r requirements-optional.txt
pocketport doctor
python -m unittest discover -s tests -v
```

### Translate and build a native function

```sh
pocketport lift-function function.bin --isa arm64 --out function.c
pocketport function-project function.bin --isa arm64 --arg 19 --arg 23 --expect 42 --out work-private/function
pocketport function-build work-private/function --execute-trusted-build
pocketport function-build work-private/function --native --execute-trusted-build
```

Supply reviewed input code and the appropriate ABI, entry address, RAM layout and test vectors. The generated project includes C99, a CFG report, an input manifest, build logs and hashes. [Function pipeline](docs/FUNCTION_PIPELINE.md).

### Investigate and adapt existing source

```sh
pocketport inspect-source /private/project
pocketport investigate /private/project --source ps1 --target new3ds
pocketport frontier-platforms
pocketport frontier-route xbox360 new3ds
pocketport image-map /private/game.elf
pocketport extract-code /private/game.elf --segment load-0 --offset 0 --count 16 --out /private/block.bin
```

[Source-engineering guide](docs/SOURCE_PORTING.md) · [Source audit](docs/SOURCE_PROJECT_AUDIT.md) · [External recompilers](docs/EXTERNAL_RECOMPILERS.md).

### Prepare and verify assets

```sh
pocketport asset-lz4 asset.bin --out asset.ppl4
pocketport mesh-obj /private/mesh.obj --out /private/mesh.ppmg
pocketport mesh-validate /private/mesh.ppmg
pocketport mesh-compact /private/mesh.ppmg --out /private/compact.ppmg
pocketport dds-convert /private/texture.dds --out /private/texture.pptr
pocketport dds-tex3ds /private/texture.dds --out /private/texture.t3x
pocketport texture-budget examples/performance/textures.json
```

[Asset conversion recipes](docs/CONVERSION_RECIPES.md) · [Resource pipeline](docs/RESOURCE_PIPELINE.md) · [Graphics](docs/GRAPHICS.md).

### Measure and improve native runtime

```sh
pocketport perf-diagnose frames.csv --target-fps 30
pocketport perf-compare before.csv after.csv
pocketport perf-session session.csv --target-fps 30
pocketport pack-audit engine-contract.json pack-manifest.json /private/converted
pocketport scene-compare reference.json candidate.json --tolerance-ms 25
```

[Performance engineering](docs/PERFORMANCE_ENGINEERING.md) · [Scene integrity](docs/SCENE_INTEGRITY.md) · [Game developer toolkit](docs/GAME_DEVELOPER_TOOLKIT.md).

### Native benchmarks and neutral integration

```sh
make -C examples/performance-benchmark
make -C examples/graphics-benchmark
python -m pocketport build examples/source-harness/project.json --host
python -m pocketport test examples/source-harness/project.json --host
python -m scripts.function_smoke
```

On the native performance benchmark, **X** runs the paired CPU workload and **Y** exports frame-time and memory telemetry. The neutral source harness and machine-code integration checks exercise generated C independently of any game. The [verified workflow](https://github.com/Alexispher/pocketport-anything/actions/runs/50490025734) builds all seven distribution targets and passes their Azahar smoke gates, plus the neutral source harness as an internal native build check.

## Architecture

```text
Authorized source / executable / assets
    │
    ├── Inspect + hash → platform/engine evidence → route selection
    ├── Source adapter / external recompiler / machine-code lifter
    │       └── typed IR + CFG → portable C99 + explicit guest memory
    └── Asset conversion → PPMG / T3X / LZ4 → verified resource pack
                │
                ▼
    Portable runtime → arenas / cache / scene gate / world / worker
                │
                ▼
    Nintendo 3DS frontend → libctru + Citro3D / PICA200
                │
                ▼
    devkitARM → .3dsx + hashes → Azahar → physical-device evidence
```

| Path | Role |
| :--- | :--- |
| `pocketport/` | Python CLI, analysis, lifters, build and validation |
| `runtime/core/` | Portable C99 runtime, memory, geometry, video and data components |
| `runtime/3ds/` | PICA200 graphics, input and worker integration |
| `runtime/ui/`, `runtime/platform/` | Portable UI and native display ownership |
| `examples/`, `templates/3ds-homebrew/` | Original neutral fixtures and build contracts |
| `tests/`, `.github/workflows/` | Regression tests and native / Azahar verification |
| `docs/`, `knowledge/` | Engineering recipes, milestones and platform research |

## Documentation

- [Architecture](docs/ARCHITECTURE.md), [Hardware](docs/HARDWARE.md), [Compatibility](docs/COMPATIBILITY.md), [Native function pipeline](docs/FUNCTION_PIPELINE.md)
- [Source porting](docs/SOURCE_PORTING.md), [REA and port engineering](docs/MAKE_A_PORT_POSSIBLE.md), [External recompilers](docs/EXTERNAL_RECOMPILERS.md), [Native reconstruction](docs/NATIVE_RECONSTRUCTION.md)
- [PS1 integration](docs/PSX_INTEGRATION.md), [CPU/GPU backends](docs/CPU_GPU_BACKENDS.md), [Dual screens](docs/DUAL_SCREEN.md), [Platform routes](docs/UNIVERSAL_ROUTES.md)
- [Testing](docs/TESTING.md), [Validation](docs/VALIDATION.md), [Field test protocol](docs/FIELD_TEST_PROTOCOL.md), [Development milestones](docs/DEVELOPMENT_PROGRESS.md)
- [Changelog](CHANGELOG.md), [Release evidence](docs/VALIDATION_THIS_RELEASE.md), [Publishing](docs/PUBLISHING.md)

## AI agents and skills

Use [AGENTS.md](AGENTS.md) and [SKILL.md](SKILL.md) as the agent-facing engineering contract. They define the implementation workflow, local tool interfaces, test gates and evidence requirements. The read-only MCP integration supports scoped investigation and planning.

## Development roadmap

1. Persistent Core 1 scheduling and matched physical-device telemetry.
2. Executable loaders, automatic control-flow discovery and explicit guest service integration.
3. Broader MIPS/ARM64/x86-64 instruction and ABI coverage.
4. Native graphics, asset streaming and memory budgets measured on Old/New 3DS.
5. Independent playable ports with reproducible evidence.

## Contributing

Contributions are welcome in compiler/lifter semantics, asset conversion, runtime systems, platform adapters, tests and native QA. Keep private binaries and commercial assets outside the repository. Submit reproducible test cases and measured evidence when reporting results.

MIT — see [LICENSE](LICENSE).
