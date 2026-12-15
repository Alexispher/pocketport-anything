# Universal porting routes — December 14, 2026

Universality means accepting a target outside the existing catalog and systematically investigating distinct implementation routes. It does not mean an arbitrary binary runs today. Preserve the exact original gameplay where feasible, distinguish a native port from a reconstruction, and report the measured engineering frontier.

## Input inspection

```sh
python -m pocketport inspect-legacy /private/game.exe
python -m pocketport inspect-legacy /private/game.z64
python -m pocketport inspect-legacy /private/main.dol --format dol
python -m pocketport inspect-executable /private/game.elf
python -m pocketport detect-engine /private/game-directory
```

The new legacy inspector reads only the first 2048 bytes, identifies PS-X EXE and three N64 byte orders, and checks DOL section file ranges and entry point. DOL has no fixed magic; auto mode uses the extension and structural checks, not proof of origin. A recognized header is not proof of the exact title, revision, license, executable integrity or ABI support. Validate hashes and reference behavior separately. No extractor or external lifter is automatically executed.

## Backend research matrix

| Input family | Required engineering beyond identification |
| --- | --- |
| Portable C/C++ source | Native platform adapter, replace desktop APIs, build and validate |
| Managed C#/Java and bytecode | Licensed source or lawful semantic reconstruction, compatible runtime or AOT subset, replace engine bindings |
| 8/16-bit consoles | CPU semantics, memory map, graphics commands, audio, interrupts and timing |
| PS1 R3000A | Delay slots, GTE, BIOS, CD and SPU, GPU ordering tables and palettes |
| N64 VR4300 | Exact symbols/revision, MIPS semantics, RSP microcode, RDP translation, scheduler and saves |
| PS2 R5900 | EE/IOP/VU, DMA/GIF/GS, interrupts, overlays, audio and timing; no assumption that a MIPS backend is sufficient |
| GameCube/Wii PowerPC | DOL/REL, relocations, big-endian memory, GX/TEV, DSP, OS/IOS, controller and disc services |
| PSP/other MIPS | Exact ISA extensions, OS/graphics services, scheduling, input and audio |
| PC x86/x64 | Source or lawful function recovery, ABI, OS/middleware replacement, native graphics |
| ARM32/ARM64 | Actual instruction coverage, ABI and OS dependencies; ARM family similarity does not imply compatibility |
| Modern engines | Recover licensed source/behavior where feasible; replace render, animation, physics, scripting and asset systems independently |

Research interchangeable external lifters, decompilers, source adapters and runtime libraries when available. Pin exact versions, verify licenses, keep generated commercial data private, and require an explicit input/output contract. PocketPort's internal IR is still a narrow arithmetic translator; no external ISA backend is bundled here. The matrix is an investigation guide, not a compatibility list.

## Lessons from field failures

1. **Boot is not gameplay.** Maintain a coverage matrix for input, menus, movement, collision, combat, scripts, audio, cinematics, save/load and progression. Unknown device/service operations must report the operation and stop or enter a documented unsupported state, never silently return invented success.
2. **Frame pacing and game speed are different.** Measure logical ticks per second and displayed frames independently; protect audio service deadlines. Use a fixed simulation rate and bounded presentation scheduling. Test cutscenes, input latency and audio under load. Compare matching scenes on matching hardware and settings.
3. **Memory and streaming:** measure actual heap, linear and VRAM grants, account for simultaneous transition buffers, and use the resource pack/residency tools. Benchmark online conversion versus offline GPU-ready assets on hardware; SD reads can be slower than conversion. Track cache hits, allocation failures and lifetime ownership. Never blindly enable optimizations.
4. **GPU:** preserve blend, depth, fog, alpha, palette, texture and geometry semantics before optimizing. Cache immutable states, measure dynamic geometry repacking, GPU queue stalls and synchronization. Compare reference color/depth images; a software fallback can diagnose correctness but is not automatically fast enough for gameplay.
5. **Audio/video:** evaluate supported native DSP and media-decoder capabilities by model; convert licensed movies/audio privately when appropriate. Test underruns, sample rates, latency, synchronization, suspend/resume and end-of-stream.
6. **Old/New profiles:** optimize independently, document actual device grants and avoid mandatory New-only controls. Keep a physically usable layout with readable bottom-screen UI. Don't promise Old compatibility when measured constraints exclude it.
7. **Distribution:** clean-install and upgrade tests, exact input revision/region, checksum verification, no bundled protected assets, no overwrite of saves; record build tools and dependency versions.
8. **Regression:** retain the baseline artifact, input sequence and visual/audio/logic checks. If a change improves FPS but breaks timing, UI, saves or progression, reject it or keep it disabled until repaired.
9. **Crash reports:** collect target model, version, scene, exact input revision, build hash, reproduction steps, last successful subsystem, error address and log (redact personal data). Minimize the failure to an owned test fixture and fix the underlying implementation.

## Next backend implementation gates

- Define a versioned backend interface and capability declarations (ISA, input format, ABI, memory model, supported services).
- For each backend, implement a small owned executable fixture with reference output, then verify host semantics and native cross-build.
- Add graphics/audio service implementations with independent reference comparisons.
- Add real title-specific inputs locally only, extend coverage from boot to representative gameplay, then progress through the complete game.
- Keep route-specific failures separate: failing one route does not eliminate other feasible routes. When permission or the input is missing, record that actual blocker.

Validation for this update: four new synthetic host tests for legacy inspection passed; published source and test blob hashes matched the tested copies. Full regression suite, CLI integration execution, cross-compilation and physical-device testing were not performed.
