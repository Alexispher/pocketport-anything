# Universal Frontier — engineering track

PPA remains a CLI and agent skill. Nintendo 3DS remains its primary implemented target. The platform matrix is bidirectional research, not a universal runtime. No commercial game or leaked source is included.

## New executable functionality

| Command | Implemented scope |
| --- | --- |
| frontier-platforms | 21 source/destination research profiles |
| frontier-route SOURCE TARGET [--has-source] | Explicit ISA, graphics, services, references and evidence gates; no automatic feasibility guarantee |
| frontier-probe FILE | Bounded signatures and selected header fields; shared ELF/PE remains ambiguous; existing legacy probe reused |
| lift-ppc32 FILE --out OUT | Original big-endian straight-line 32-bit GPR subset to C99; Python interpreter for comparison |
| rage-rpf FILE | RPF7 declared TOC bounds in both byte orders; other recognized RPF versions signature only |
| rage-inventory DIR | Bounded private inventory of loose/extracted RAGE asset classes and RPF header reports |
| mesh-obj FILE --out OUT | Convert positive-index, triangulated OBJ v/vt/vn geometry to existing bounded PPMG v1, no material evaluation |

Probes are not cryptographic format verification. No encrypted archive data is read, decrypted or extracted. No user binaries are executed. The PPC subset covers addi/addis, ori/oris, xori/xoris, non-record add/subf/and/or/xor without OE; branches, loads/stores, CR, exceptions, vector and FP are unsupported. PPC64 Xenon/Cell require distinct ABI and register semantics. OBJ ignores material assignments, grouping and smoothing directives, requires explicit normals and UVs, and refuses n-gons, relative indices, out-of-range references and oversized geometry. Existing PPMG native reader can consume the result; no actual GTA scene is demonstrated.

## 3DS -> PC and other targets

Portable homebrew source can be compiled with a replacement platform layer. For ARM11 retail binaries, translation must account for SVC calls, IPC, ARM/Thumb, GPU command lists, shader semantics, audio, filesystem, scheduling and dual-display/touch roles. PC emulation (Azahar) is a reference oracle, not native conversion. The reverse direction requires exact matching behavior and authorized input. A source profile never proves a destination compiler or backend exists.

## Platform research references

- PS1/PS2: https://github.com/plaught-armor/ps-recomp ; https://github.com/PCSX2/pcsx2
- Xbox: https://github.com/sp00nznet/xboxrecomp ; https://github.com/XboxDev/nxdk
- Xbox 360: https://github.com/hedge-dev/XenonRecomp
- PS3: https://github.com/sp00nznet/ps3recomp ; https://github.com/RPCS3/rpcs3
- PS4: https://github.com/shadps4-emu/shadPS4
- PS5: https://github.com/InoriRus/Kyty (experimental reference)
- Xbox One: https://github.com/microsoft/Xbox-GDK-Samples (SDK samples, not a retail-binary runtime)
- Switch: https://github.com/switchbrew/libnx
- Switch 2: https://github.com/NeXoNetwork/NeXo2-emu (experimental, independently verify)
- GameCube/Wii: https://github.com/dolphin-emu/dolphin ; https://github.com/dougchansan/GekkoCTR
- Wii U: https://github.com/cemu-project/Cemu ; https://github.com/devkitPro/wut
- PSP: https://github.com/hrydgard/ppsspp
- GB/GBC/GBA: https://github.com/mgba-emu/mgba
- PC: https://github.com/libsdl-org/SDL
- 3DS: https://github.com/azahar-emu/azahar ; https://3dbrew.org/wiki/3DSX_Format ; https://3dbrew.org/wiki/NCCH

These references are leads, not audited dependencies; verify source availability, license, commit, ABI and output independently. Do not import incompatible source into MIT code.

## AAA tracks: GTA IV and GTA V

Use legitimate local game inputs. No complete authorized original GTA IV/V engine source was identified in the research performed for this branch. GTA V asset tooling: https://github.com/dexyfex/CodeWalker ; https://github.com/Two-Play/openRAGE . GTA IV independent reconstruction candidate: https://github.com/Funkapppeee/liberty . RPF7 header reference: https://github.com/dexyfex/CodeWalker/blob/master/CodeWalker.Core/GameFiles/RpfFile.cs ; independently written bounded metadata probe only.

1. Record exact release, platform, private input hashes and licenses.
2. Run rage-inventory; export reviewed authorized meshes with an external tool. Keep all game files out of git.
3. Convert one triangulated mesh via mesh-obj; verify PPMG and use existing mesh reader. Extend to materials, texture conversion, world placements and collision separately.
4. Build a streamed static scene with original coordinates, collision and a measured residency budget using existing pack-resources, residency-budget and cache facilities. Verify on 3DS.
5. Add movement, vehicles, physics, scripts, mission state, audio, UI and saves against reference behavior. Independently investigate Xbox 360/PS3 recompilation versus source or reconstruction. Recompiling CPU instructions alone cannot implement RAGE or fit a modern game into 3DS memory.
6. Progress from a verified vertical slice to representative missions and full-game coverage, without conflating a reconstruction, native port, or streamed game.

For GTA V, world complexity, graphics, resource streaming, CPU throughput and memory are substantial unresolved obstacles; no full port or FPS is claimed. Investigate on higher-resource destinations independently.

## Validation

Run `python -m unittest discover -s tests -v` and the existing native CI. New tests exercise routing, headers, RPF bounds, inventory, OBJ round trip and generated C versus known PPC results, plus CLI dispatch. Record actual results before release. No test or physical device result is claimed by this document.

## Cross-ISA executable fixture

`lift-isa FILE --isa arm32|arm64|x86|x86-64 --out OUT` translates documented straight-line register operations into portable C99. A32: unconditional little-endian ADD/SUB/AND/EOR/ORR/MOV/MVN, unshifted register or rotated immediate, no S bit or PC. A64: ADD/SUB immediate without flags/SP, MOVZ/MOVK with W/X width semantics. x86/x64: MOV immediate, MOV register-register and NOT register, with supported REX decoding and 32-bit destination zero extension. No memory, branching, flags, ABI, Thumb, vector or exception support. The Python interpreter checks register results; it is not a full CPU oracle.

The original five-ISA benchmark uses synthetic PPC32, ARM32, ARM64, x86 and x86-64 instruction streams. It generates C functions and compares known outputs on a host, then CI attempts real ARM11 packaging. The native 3DSX displays each result when actually run; compilation does not prove its on-device execution.

    PYTHONPATH=. python examples/frontier-benchmark/generate.py /tmp/frontier.c
    cc -std=c99 -Wall -Wextra -Werror /tmp/frontier.c examples/frontier-benchmark/main.c -o /tmp/frontier
    /tmp/frontier

The bridge is a starting point for architecture-specific expansion, not a full binary recompiler.

For A64 MOVK, test the high halfword at LSL #48 as well as low shifts. Register slots representing stack pointers have no stack/memory semantics in these isolated blocks.

## Executable mapping and retro ISA expansion

Use `image-map FILE` for ELF32/64 in either byte order, PE32/PE32+, DOL and 3DSX. It maps file-backed versus zero-initialized memory, segment permissions, and virtual addresses where present. 3DSX reports segment-relative locations without applying relocations. ELF dynamic linking, PE imports/relocations, compressed/encrypted containers, DOL overlays and 3DSX relocations are not implemented. `extract-code FILE --segment NAME --offset 0 --count 16 --out block.bin` extracts only an explicitly chosen file-backed executable range; the offset is relative to that segment. Output is unrelocated and not guaranteed to start on an instruction boundary.

`lift-retro FILE --isa sm83|thumb --out block.c` implements original C99 emission for selected register and immediate ALU instructions. SM83 implements register LD, immediate LD, ADD/ADC/SUB/SBC/AND/XOR/OR/CP and INC/DEC with ZNHC flags (no [HL] memory operations). Thumb implements MOVS, ADDS, SUBS, CMP immediate and non-PC/SP high-register MOV with NZCV flags. It assumes no IT state and implements no timing, instruction fetch, guest memory, exceptions or branches. The SM83 generated function takes nine uint8_t slots B,C,D,E,H,L,unused,A,F; Thumb takes seventeen uint32_t slots R0..R15,NZCV (bits 31..28).

References: https://gabi.xinuos.com/v42/elf/07-pheader.html ; https://learn.microsoft.com/en-us/windows/win32/debug/pe-format ; https://www.3dbrew.org/wiki/3DSX_Format ; https://gbdev.io/pandocs/ ; https://support.arm.com/documentation/dui0473/k/arm-and-thumb-instructions/mov .

These bridges increase actual CPU and executable-format coverage without claiming complete Game Boy, GBA or 3DS binary compatibility.

## PowerPC64 and RAM-aware translation

`lift-ppc64` extends the existing integer decoder with full 64-bit GPR widths, sign-extended ADDI/ADDIS immediates and modulo-64 arithmetic. `lift-ppc-memory --bits 32|64` emits an isolated C99 function with caller-owned, bounded big-endian RAM and explicit guest base. It supports the previous integer operations plus non-update D-form LWZ, LBZ, LHZ, LHA, STW, STB, STH. Memory errors are explicit (-2 alignment/below base, -3 extent; -1 null pointer); earlier completed instructions are not rolled back. No LD/STD, indexed/update forms, flags, branch, exception, SPU, VMX, MMIO, OS, GPU or commercial compatibility is claimed. Separate runtime integration is required for Wii, GameCube, Wii U, Xbox 360 and PS3.

## Xbox, Switch and PSP executable/container mapping

The same image-map command now understands XBE section tables, NSO stored and decoded segment sizes, NRO segment extents and PBP member ranges. XBE entry encoding and kernel imports are not resolved; NSO compressed segments are mapped but cannot be extracted as code; NRO reports module-relative addresses; PBP members are not automatically treated as executable code. No signature verification, decryption, decompression or relocation. Sources: https://xboxdevwiki.net/Xbe ; https://switchbrew.org/wiki/NSO0 ; https://switchbrew.org/wiki/NRO ; https://playstationdev.wiki/ps3/PBP .

## Published validation (v0.5.0)

CI run [49617076590](https://github.com/Alexispher/pocketport-anything/actions/runs/49617076590), tested code revision abaef2b0763a9a07aa318e1e2e5a7adc7ecb2555: 220/220 host tests, nine multi-ISA fixture checks, and native 3DSX build passed. Frontier artifact SHA-256: `ba18640be052a843f31d3afc3b2149fce71a947806cb479c0f7b82e0c1e2d0fe`. See the release validation ledger. No emulator/device execution asserted.


## Port workflow and proof gates

See [Port workflow](PORT_WORKFLOW.md) for the integrated investigation command, immutable attempt journal, evidence packet requirements and read-only MCP interfaces. No automatic gameplay proof is inferred.
