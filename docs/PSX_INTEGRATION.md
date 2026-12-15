# PS1 integration milestone — v0.4.5 (2026-12-14)

This milestone connects an owned PS-X EXE fixture to the static MIPS lifter, real guest-address dispatch, a PS1 memory bus, C99 compilation and a native 3DS build recipe. It is not an implementation of a complete PS1, N64 or AAA runtime.

## Reproduce the benchmark

From the repository root, with Python 3.10+ and a host C compiler:

```sh
python -m pocketport psx-fixture /tmp/pp-fixture.exe
python -m pocketport inspect-legacy /tmp/pp-fixture.exe
python -m pocketport prepare-psx /tmp/pp-fixture.exe --code-bytes 64 --out /tmp/pp-generated.c
cc -std=c99 -Wall -Wextra -Werror -I runtime/core /tmp/pp-generated.c runtime/core/pp_psx_bus.c examples/psx-benchmark/main.c -o /tmp/pp-benchmark
/tmp/pp-benchmark
```

Expected output: `PSX fixture: PASS (rc=0, result=42)`. The fixture contains only original project-owned instructions and data. Its PS-X EXE header and payload are 2048-byte aligned. The test exercises JAL, JR, indirect dispatch, a delayed load in a JR delay slot, and data access through the uncached RAM alias. The host test also checks JALR, budget-resume and invalid dynamic targets. This is a tiny correctness benchmark, not a performance benchmark or a playable game.

For a native benchmark with installed devkitPro 3ds-dev (devkitARM, libctru, Citro3D, 3dsxtool):

```sh
python -m pocketport prepare-psx /tmp/pp-fixture.exe --code-bytes 64 --out examples/psx-benchmark/generated.c
make -C examples/psx-benchmark
```

The Makefile links the native console harness, generated C, memory bus, texture helpers, GP0 decoder and Citro3D adapter. The harness displays only the CPU fixture result; it does not exercise the Citro3D renderer. A successfully built .3dsx still requires execution in Azahar and on physical hardware. Press START to exit on console. Do not use the benchmark with private commercial code or publish generated code/assets; use a private workspace instead.

## Address dispatch and load delays

The old raw-block CLI and C ABI remain unchanged. The optional PS1 guest-base mode adds J/JAL/JR/JALR (excluding unpredictable JALR with identical link/source register), using actual aligned guest addresses mapped to the known static code region. It writes link addresses before the delay slot, retains pending loads and branches across budget boundaries, and executes delay slots before dispatch. Unknown targets and targets into classified delay slots fail closed. A reserved 0xfffffffc return address is an explicit host harness boundary, not a real BIOS routine. Alternate entry into delay slots, calls outside the static region, relocations, exceptions and self-modifying code are unsupported.

The PS-X EXE preparer requires an explicit entry-relative code range (max 4096 words), a payload <=64 KiB fitting within the physical 2 MiB RAM window, and supported header fields. It rejects separate data/BSS and stack overflow. It does not discover code versus data automatically, emulate BIOS initialization or execute a game. Generated C includes the payload: keep it local. Outputs are exclusive-created, never overwrite inputs.

## PS1 memory bus

The fixed retail configuration exposes 2 MiB RAM mirrored within the first 8 MiB of KUSEG/KSEG0/KSEG1. Scratchpad is 1 KiB, visible through KUSEG/KSEG0 but not KSEG1. Aligned 1/2/4-byte accesses use explicit little-endian byte operations; ordinary RAM does not invoke MMIO callbacks. The caller supplies correctly sized RAM and scratch buffers. Unknown addresses and unsupported I/O fail. The callback interface covers physical I/O addresses 0x1f801000..0x1f801fff; it does not implement DMA, timers, GPU, SPU, IRQ, BIOS, cache control, expansion or device timing. A failed callback must not have side effects.

## PS1 graphics semantics

The new portable texture helpers implement reference sampling for 1 MiB VRAM, 4-bit/8-bit CLUT and 15-bit direct texture pages, wrapping and texture-window address transforms. They preserve BGR555/STP words. Reference pixel math applies 128-neutral color modulation, clamps to 5-bit, treats zero as transparent, implements the four STP-gated semi-transparency modes and checks/sets destination mask bits. Dithering, exact rasterization, untextured primitive blending, GPU cache visibility, VRAM transfers, and hardware timing are not implemented here.

These helpers are not yet connected to PICA200 rendering. Preserve ordering-table order, avoid imposing depth testing on ordinary PS1 painter-order primitives, transform raw UVs into the correct normalized coordinates, and retain STP/mask semantics instead of equating them with alpha. Use the portable pixel math as a test oracle for future native TEV and texture swizzle implementations; validate exact visual and depth output before enabling optimized native paths. No GPU speedup is claimed.

## Verification

Four new tests and 19 previous locally available tests passed (23 total). The host benchmark ran with strict warnings and UBSan. The bus and texture source also compiled to ARM11-targeted relocatable objects using Clang. New source/test blobs were verified against tested local copies. Full repository checkout and devkitARM were unavailable locally, so the final regression and SDK verification ran on GitHub Actions.

Full CI verification: [run 49447797887](https://github.com/Alexispher/pocketport-anything/actions/runs/49447797887), tested source commit `30072167329377ee836c268cd33bae5062c4065c`. All 190 unittests passed and the actual CLI smoke test returned `PSX fixture: PASS (rc=0, result=42)`. The initial CI attempt exposed the missing optional lz4 dependency; installing requirements-optional.txt fixed it without skipping tests. The native job used devkitARM 16.1.0, linked libctru and Citro3D (including the experimental adapter) and produced benchmark.3dsx with verified 3DSX magic and SHA-256 `386db5d6d8fec95f3e816c8d0d02822671594f622f276d4ff7ee751886d31356`. The [workflow artifact](https://github.com/Alexispher/pocketport-anything/actions/runs/49447797887/artifacts/16836011950) is the synthetic fixture only. Emulator and physical console execution, native GPU rendering parity and commercial game compatibility remain unverified.

Technical references: [PSX-SPX memory map](https://psx-spx.consoledev.net/memorymap/), [CPU specifications](https://psx-spx.consoledev.net/dev/ps1/cpu/cpuspecifications/), [GPU rendering attributes](https://psx-spx.consoledev.net/dev/ps1/gpu/rendering-attributes/), [GPU miscellaneous](https://psx-spx.consoledev.net/dev/ps1/gpu/misc/), [devkitPro 3DS examples](https://github.com/devkitPro/3ds-examples). No other game-port code or assets were imported.
