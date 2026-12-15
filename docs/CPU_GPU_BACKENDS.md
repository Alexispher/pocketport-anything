# CPU and graphics backend foundation (2026-12-14)

## Experimental MIPS-I block lifter (implemented and host tested)

```sh
python -m pocketport lift-mips /private/raw-block.bin --endian little --out /private/lifted.c
```

Input is 1..4096 raw 32-bit instructions from an isolated, operator-identified function region, not a ROM, disc image, ELF, or PS-X EXE. Extract only authorized code privately. The generated C99 function `pp_mips_block(uint32_t r[32], uint32_t *pc, uint32_t budget)` takes disjoint register and word-index state; initialize pc=0. Returns 0 at a recognized JR $ra boundary, 1 when the budget is exhausted, 2 at an invalid word index. A return is modeled as a function boundary, not execution at the guest RA address.

Supported register-only subset: ADDU, SUBU, AND, OR, XOR, NOR, SLTU, SLL, SRL, SRA, ADDIU, ANDI, ORI, XORI, LUI, SLTIU, BEQ, BNE, and canonical JR $ra. Branch predicates are evaluated before the mandatory delay slot. A control transfer and its slot require two budget units; there is no partial branch execution. Guest register zero is constant. Unsupported encodings, branches outside the region, control transfer within a delay slot and direct branches targeting a delay slot fail closed. Big/little endian inputs are supported. Falling off a block is not success.

Missing: loads/stores and R3000A load delays, guest addresses and memory mapping, exceptions, external calls/indirect jumps, HI/LO, multiply/divide, GTE, COP0, overlays, relocations, interrupts, timing, ABI, and actual console runtime services. This is NOT a PS1, N64, PS2 or PSP game recompiler. Use the exact ISA specifications; later MIPS implementations have materially different extensions. Do not apply this lifter to an entire commercial executable.

## Graphics foundation

`runtime/core/pp_draw.c` expands a validated uint16-indexed triangle list into a caller-owned stream of float XYZ, UV and RGBA. It checks capacity, finite attributes, color range and index bounds before writing; buffers must not overlap. This is a correctness/reference path; index expansion costs memory and is not a recommendation to use it for every mesh. Preserve indexed GPU submission for large scenes after validation.

`runtime/3ds/pp_pica.c` is an experimental native Citro3D adapter for already prepared triangle vertices. It maps normalized vertex color, texture and modulation materials to TEV, basic opaque/straight-alpha/additive RGB blending, and explicit depth comparison/write state. It configures vertex attributes, buffer layout, cache flush, and triangle submission. Requires caller-managed linear memory, a compatible shader with XYZ/UV/RGBA inputs at v0/v1/v2 and correct output routing, a valid render frame and target, viewport, projection, depth mapping, texture and GPU completion ownership. The caller is responsible for other state including fog, stencil, alpha testing, culling, fragment mode and lighting. The adapter is not a decoder for GX, RDP, GS, Direct3D or Vulkan, and has not been compiled against the actual 3DS SDK or rendered on a console. Do not claim visual equivalence without a paired reference capture.

## Research and next implementation gates

- CPU: use architecture-specific external lifters where licensed and validated, or extend owned instruction fixtures with memory accesses, exact delay semantics, control flow and ABI tests. N64Recomp and DolRecomp solve portions of CPU translation, not the whole platform. Never assume generated C is enough to run a game.
- GPU: isolate command decoding from normalized render state and native submission. Implement format-specific command/texture/vertex decoders, fail closed on unknown operations, and test original vs native color/depth, blending, clipping and lifetime. Only optimize after correctness, with indexed buffers and state reuse.
- Runtime: integrate platform memory, audio, storage, timing, interrupts and input; preserve legal provenance and keep copyrighted generated code out of public version control.
- Acceptance: host semantic fixtures, actual devkitARM build, emulator rendering and interaction, hardware timing and sustained progression are distinct gates.

References: [MIPS/PSX instruction semantics](https://psx.wiki/hardware/cpu/instruction-set/), [Citro3D API](https://github.com/devkitPro/citro3d), [libctru](https://github.com/devkitPro/libctru), [3DS examples](https://github.com/devkitPro/3ds-examples), [N64Recomp](https://github.com/N64Recomp/N64Recomp), [DolRecomp](https://github.com/ExpansionPak/DolRecomp). No external game project source or assets were copied.

## Validation

Four focused host tests passed: unsupported instructions rejected, endian normalization, compiled C99 execution with a loop and delay slots, and C99 triangle expansion including invalid capacity/index/NaN rejection. The four published source/test blobs were compared against the exact tested local Git blob IDs. The optional Citro3D adapter was authored against the upstream public API signatures but remains unbuilt and untested. Full-suite regression, CLI integration execution, devkitARM, emulator, physical device and commercial game validation remain outstanding.
