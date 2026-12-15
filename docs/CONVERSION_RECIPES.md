# Reusable conversion recipes — v0.4.6 (2026-12-14)

Large games need many distinct converters, and frequently the most expensive work is repeated unnecessarily. PocketPort now includes a local, explicitly trusted, resumable file conversion runner. It is not a sandbox, dependency installer, universal engine converter, or license bypass.

## Run a recipe

```sh
python -m pocketport run-recipe examples/recipes/media.json --source /private/inputs --cache /private/converted-cache --execute-trusted-tools
```

The example expects input.wav and input.png in the private input directory and installed FFmpeg and tex3ds executables on PATH. It produces mono signed 16-bit PCM WAV at 16 kHz and a real RGBA8 T3X texture. This sample audio rate is a deliberate fixture choice, not a universal recommendation; choose each bank's actual required fidelity and hardware budget. The texture is not resized or repacked automatically. Use a supported power-of-two test PNG. Neither tool nor game files are downloaded or bundled.

A recipe contains environment_id (operator-managed toolchain/dependency fingerprint) and up to 256 ordered steps. Each step declares id, tool, args, inputs, outputs, timeout in seconds. Input references are source:relative/path or earlier-step-id:output-name. Arguments use complete tokens {in:name} and {out:name}. Output names must be portable individual filenames. A converter with directory output can be integrated through a reviewed adapter that produces a single file archive or enumerated individual files; arbitrary directory export, parallel scheduling and automatic tool installation are not implemented.

Each step runs with an argument vector, not an implicit shell, in a private staging directory. The cache key includes tool file SHA-256, resolved executable path, declared environment identity, step configuration, input paths and content hashes. A successful step must produce all and only the declared nonempty files; it is published by directory rename and verified before reuse. Failed steps are not published; earlier validated stages remain available. On failure, the last 4096 bytes of converter output are included in the error for nonzero exits. A stale .recipe-lock requires manual review. Do not edit cached files: corruption fails closed. Delete a corrupt entry manually only after checking it is not in use.

This is a trusted local workflow, not hermetic reproducibility or authentication. External tools can access the host, network or other files and can spawn children; review all code, arguments and dependencies, do not pass untrusted recipes, use OS isolation when needed, keep private output out of Git, and update environment_id when shared libraries, tool dependencies, locale or configuration change. There are no disk quotas or guarantees against process-tree side effects. Input hash checks detect ordinary changes but cannot undo them. Do not publish proprietary output. Actual game conversion requires title-specific extraction, reconstruction and runtime validation.

## Architecture-independent engineering routes

| Task | Tools to investigate and integrate locally | Required proof |
| --- | --- | --- |
| Source or lawful decompilation | Ghidra, REA, CMake, devkitARM | Buildable source, original gameplay comparisons, license and dependencies |
| PS1 CPU translation | Existing R3000A lifters or PocketPort's bounded MIPS backend | Exact BIOS/device/overlay behavior and target tests |
| N64 recompilation | N64Recomp | Correct function metadata, RSP/RDP, audio, timing and 3DS runtime |
| GameCube/Wii CPU translation | DolRecomp | DOL/REL identity, ABI, GX/TEV, OS/IOS and DSP services |
| PS2 translation | R5900-specific recompilers | EE/IOP/VU, GS, DMA and device timing; review licenses before reuse |
| Unity asset export and managed code recovery | AssetRipper, ILSpy | Authorized export; native implementation of scripts, physics, scene transitions, animation and state machines |
| Meshes and animation | Blender, Assimp | Coordinate systems, material/collision parity, animation fidelity |
| Texture encoding and sprite atlases | tex3ds, Citro2D, Citro3D | Actual T3X, UV/orientation and GPU render validation |
| Audio/video | FFmpeg, NDSP, platform decoder APIs | Bank/sample-rate budgets, deadlines, synchronized cutscenes |
| Profiling | GCC instrumentation/PGO, measured device logs | Same build/scene/controls; game speed, FPS, memory and audio separately |

Tool references: [AssetRipper](https://github.com/AssetRipper/AssetRipper), [ILSpy](https://github.com/icsharpcode/ILSpy), [Ghidra](https://github.com/NationalSecurityAgency/ghidra), [N64Recomp](https://github.com/N64Recomp/N64Recomp), [DolRecomp](https://github.com/ExpansionPak/DolRecomp), [tex3ds](https://github.com/devkitPro/tex3ds), [FFmpeg](https://ffmpeg.org/), [Blender](https://www.blender.org/), [Assimp](https://github.com/assimp/assimp), [Citro2D](https://github.com/devkitPro/citro2d), [Citro3D](https://github.com/devkitPro/citro3d). These are independent upstream tools, not bundled dependencies or claimed compatible game backends. Verify exact version and license. No game-port source or assets were imported.

The most valuable strategy for AAA work is to reuse existing licensed source and correct external translation tools, separate per-title reconstruction from shared native subsystems, and retain verified conversion outputs across iterations. Do not automatically trade gameplay mechanics for FPS. Profile original simulation ticks, rendering and audio independently. Establish the exact final asset contract and validate every required file before packaging.

## Verification

Eight new focused host tests passed locally, including real FFmpeg 7.1.5 sample conversion and cache reuse. Source/test/example Git blob hashes matched the locally tested files. The updated CI runs the full regression suite, actual recipe CLI with FFmpeg and tex3ds, and preserves the prior PS1 native fixture build. Full CI passed in [run 49448895977](https://github.com/Alexispher/pocketport-anything/actions/runs/49448895977) at tested commit `39fa10b85819bfe35dc39da99041860178499635`: 198/198 unittests (no skips), PS1 fixture result 42, real FFmpeg recipe CLI and cache reuse, real tex3ds recipe CLI and cache reuse, and native devkitARM 16.1.0 benchmark linking and packaging. The first CI attempt exposed missing FFmpeg on the runner; explicit installation fixed it without disabling tests. The native benchmark retained SHA-256 `386db5d6d8fec95f3e816c8d0d02822671594f622f276d4ff7ee751886d31356`. No commercial game or hardware runtime compatibility is established by a successful conversion.


## External recompilation recipes

See [External recompilers](EXTERNAL_RECOMPILERS.md) for the directory-to-ZIP adapter, example private recipes and explicit upstream inputs. Real upstream title runs remain unverified.
