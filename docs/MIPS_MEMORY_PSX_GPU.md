# MIPS RAM and PS1 polygon backend foundation — 2026-12-14 (Brazil time)

This update extends actual instruction lifting and foreign graphics command decoding, without claiming complete CPU or GPU emulation.

## MIPS-I memory lifter

```sh
python -m pocketport lift-mips-memory /private/raw-block.bin --endian little --out /private/lifted.c
```

The generated function is `int pp_mips_memory(PPMipsState *s, uint8_t *ram, size_t len, uint32_t base, uint32_t budget)`. The emitted C contains the state definition. Initialize it to zero, seed input registers and provide one caller-owned writable contiguous RAM window with a guest base address. State and memory must be disjoint. The program counter is a word index; callers must preserve the entire state between budget-limited calls, rather than modify pending branch/load internals. Code is static, separate from data, and self-modifying code is unsupported.

In addition to the previous isolated ALU subset, this route implements LB/LBU/LH/LHU/LW, SB/SH/SW, signed comparisons, variable shifts, BLEZ/BGTZ/BLTZ/BGEZ, R3000A-style one-instruction load delays and resumable local branch delay slots. Both byte orders are supported; the selected byte order applies to instruction and data bytes. Consecutive loads to the same register cancel the earlier pending load. A direct write in the delay slot overrides a pending load. Guest register zero is fixed. Memory accesses validate address wrap, alignment and window bounds before accessing RAM. On a RAM fault the faulting instruction does not retire; a prior branch or load may remain pending. Return statuses: 0 modeled JR $ra function boundary, 1 instruction budget exhausted, 2 invalid state/program counter, 3 RAM fault. The boundary is not an actual guest return address; do not concatenate independently emitted functions as a real call ABI. Pending load state is retained at the boundary.

Still missing: complete instruction and exception semantics, actual guest address mapping/MMIO, instruction fetch and cache behavior, unaligned merge instructions, HI/LO, GTE/COP0, guest calls/relocations, interrupts, timing and full platform services. Unsupported encodings fail during generation. This is a bounded compiler experiment, not an entire PS1 or MIPS executable translator. Existing lift-mips ABI is unchanged.

## PS1 graphics packet decoding

Compile `runtime/core/pp_psx_gpu.c` with its header. `pp_psx_polygon` accepts exactly one host-endian GP0 polygon command packet and signed draw offsets. It decodes flat and Gouraud triangles/quads, raw UV texels, CLUT/page words, texture and semi-transparency flags. Quads are expanded to the two triangles defined by the source packet. It emits the existing PPVertex layout with guest pixel XY, zero Z and normalized RGBA. Invalid command class/length/offset fails without changing output.

`pp_psx_texel` expands an individual 15-bit source color to RGBA8 and preserves STP separately. Zero texels are transparent; nonzero black with STP is not the same as zero. This is a texture decoding primitive, not a palette/VRAM cache or a complete blend implementation.

The renderer must still implement coordinate clipping and raster rules, texture page and CLUT lookup, wrapping, texture window, color modulation, dithering, mask-bit semantics, the four PS1 semi-transparency modes, VRAM copies and synchronization. Do not feed raw UV/pixel coordinates directly to a shader expecting normalized coordinates. Do not approximate STP as ordinary alpha. The previous experimental Citro3D adapter is not automatically connected to this decoder; a correct native renderer and device parity tests remain to be built.

## Validation record

Eight new focused host tests and four previous CPU/geometry tests passed (12 total). Tests compiled generated C and the GPU decoder with strict C99 warnings and undefined-behavior sanitizer where applicable. A fixed-seed arithmetic check used 204 boundary/random values. An example generated MIPS routine and the GPU decoder were also compiled to relocatable ARM EABI objects using Clang with `--target=arm-none-eabi -mcpu=mpcore -marm -ffreestanding -std=c99 -O2 -Wall -Wextra -Werror -c`; ELF attributes identified ARMv6/MPCore. This is object-level architecture compilation, not a devkitARM link, 3DSX build or console execution.

The five published new code/test blobs were matched to local tested Git blob hashes. Full repository regression and full CLI integration were not run because the complete checkout is not accessible in the local test environment. Actual devkitARM/libctru/Citro3D, emulator, device and commercial game tests remain outstanding.

References: [PSX-SPX CPU specifications](https://psx-spx.consoledev.net/dev/ps1/cpu/cpuspecifications/), [PSX-SPX polygon commands](https://psx-spx.consoledev.net/dev/ps1/gpu/render-polygon-commands/), [PSX-SPX rendering attributes](https://psx-spx.consoledev.net/dev/ps1/gpu/rendering-attributes/), [PSX instruction set](https://psx.wiki/hardware/cpu/instruction-set/). No third-party game project code or data imported.
