# Native function pipeline (v0.6.0)

A reviewed raw machine-code region can be translated into a bounded, resumable C99 function. ARM64 and x86-64 share typed operands, instruction IR, CFG recovery, checked dispatch and C lowering. The existing MIPS-I backend and new MIPS32 profile preserve their own architectural state and delay slots. The project generator accepts each backend.

## Run

```sh
python -m pip install -e . -r requirements-optional.txt
python -m pocketport lift-function code.bin --isa arm64 --abi aapcs64 --base 0x1000 --out generated.c
python -m pocketport function-project code.bin --isa arm64 --base 0x1000 \
    --arg 19 --arg 23 --expect 42 --ram-bytes 65536 --out work-private/function
python -m pocketport function-build work-private/function --execute-trusted-build
# In the devkitPro environment:
python -m pocketport function-build work-private/function --native --execute-trusted-build
```

For x86-64, select `--abi sysv` or `--abi win64`; MIPS32 uses `--abi o32` with `--endian big` or `little`. Input is an aligned explicit raw MIPS/A64 code region or variable-length x86 machine code. Use `image-map` and `extract-code` to inspect and isolate reviewed executable regions. Use `--ram-image file.bin`, `--ram-base 0x8000`, and repeated `--arg` to pass guest addresses and integer arguments. `--entry` selects a decoded boundary on ARM64/x86-64. Code and host RAM are disjoint. Literal data and dispatch tables must be present at their guest RAM addresses. The code bound is 16 KiB/4096 instructions, guest RAM at most 16 MiB, step budget at most 100 million. An unsupported operation is rejected, not ignored.

Outputs: `translated.c`, `runner.c`, `inputs.h`, graph report, Makefile, smoke sequence and a SHA-256 manifest. Build verifies every generated input before compiling. The host test must return successfully and match the supplied expected result; cross-compilation emits a real 3DSX, validates magic, and records compiler/build logs and hashes. Run the smoke sequence using `azahar-test` with an installed reviewed adapter or the CI emulator job. A function return is not a full-game test.

## ISA contract

| Backend | Implemented scalar semantics |
| --- | --- |
| ARM64 | 32/64-bit integer ALU, shifted/extended operands, bitfields, flags NZCV, carry/borrow chains, multiply-add, signed/unsigned divide, indexed/immediate/pre/post/literal and pair RAM access, conditional select, compare/test branches, register/direct calls and returns, finite scalar FP arithmetic and compare |
| x86-64 | Integer register/stack ABI (SysV and Win64), partial byte/word registers including high byte forms, ALU/flags, ADC/SBB, shifts, sign/zero extension, SIB/RIP-relative access, LEA, conditionals/SETcc/CMOV, calls, returns and indirect dispatch, finite scalar SSE arithmetic and compare |
| MIPS-I/R3000 | Existing register ABI, architectural load and branch delay slots, explicit RAM, PS1 guest mapping/IO boundary |
| MIPS32 | Immediate load profile, likely branches with annulled slots, mapped direct/indirect jump/call/return, HI/LO multiply/divide, aligned integer memory, scalar COP1 moves, load/store, finite arithmetic/compare/conditional branch |

The 64-bit IR reports decoded instruction boundaries and direct successors; indirect target dispatch accepts only decoded instruction addresses. Translation emits direct C99 operations and an address switch. Guest-memory faults stop before writes when possible, and exhaustion preserves PC/state. Integer calling conventions do not implement aggregate/vector argument marshalling. FP support is finite scalar arithmetic; NaNs, floating exceptions, rounding-mode changes, SIMD, atomics, threading, arbitrary OS services and whole-program linking are not part of these function profiles. MIPS32 is not a complete R4300/N64 translation.

Explicit MIPS32 overlay relocation accepts a resolved-symbol manifest with `base`, `endian`, and `relocations`. Each relocation has `kind`, `offset`, `value`; kind `HI16_LO16` also has `lo_offset`. Kinds: R_MIPS_32, R_MIPS_26, HI16_LO16. Values are resolved 32-bit symbol addresses (including any intended addend); the tool refuses overlapping offsets, invalid instruction pairs and out-of-region jumps.

```sh
pocketport mips-relocate overlay.bin relocations.json --out work-private/overlay.bin
```

## Native runtime

- `pp_arena`: supply platform-owned backing memory and its FCRAM, linear or VRAM budget. Aligned allocations and explicit marks; rewind/reset invalidate older marks. `PPFixedPool` handles carry generations; stale and double releases fail. These are single-owner components.
- `pp_asset_stream_load`: use with `pp_cache_acquire` and the verified pack reader. Supply independent scratch and output capacities. File members beginning with PPL4 encode a little-endian decoded length followed by a raw LZ4 block. Do not use PPL4 as the prefix of a raw member. Python `asset-lz4` generates that format. `pp_lod_select` chooses ordered LODs against distance and residency budget.
- `pp_pica_pool_draw`: allocate a linear vertex pool once; reset/submit after a synchronized frame begins. Adjacent equal material keys merge without reordering; GPU lifetime extends until completion. PICA RGBA8 texture data uses 8x8 Morton order with ABGR bytes. The caller owns render target, shader, uniforms, and textures. The graphics benchmark demonstrates both screens and actual submission.
- `pp_input_native_scan`: normalized button edges, circle/C-stick, touch, optional gyro; configurable axis threshold or button mapping. Sensor availability is explicit.
- `pp_worker`: one opted-in job on Core 1, join and restore CPU limit; no graphics API on worker. The performance benchmark X runs matched serial and paired CPU workloads, checks results and reports measured wall times. Y exports frame-time and owned-memory CSV rings. No FPS improvement is inferred from the workload alone.

## Evidence

`python -m unittest discover -s tests -v` exercises differential host C, both x86 integer ABIs, A64 semantics, MIPS32 endian/likely/FP/HI/LO, explicit relocations, LZ4 reference comparisons, render and input helpers, pool stress, cache corruption and reproducible function project contracts. The mandatory workflow separately builds PSX, Frontier, Star Catcher, performance, graphics and three function artifacts and runs owned emulator smoke sequences. Evidence for physical consoles: `UNVERIFIED_ON_HW`.
