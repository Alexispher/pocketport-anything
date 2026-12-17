# Resource pipeline and performance engineering — 2026-12-14

This update implements a reusable host-to-runtime resource format and a memory-residency estimator. It does not implement a new console ISA translator, engine, full game, or GPU renderer.

## 1. Create and consume indexed resource packs

Prepare your own converted assets privately, then write a UTF-8 manifest beside the inputs:

```json
{"resources":[{"id":1,"path":"converted/terrain.bin"},{"id":2,"path":"converted/texture.t3x"}]}
```

```sh
python -m pocketport pack-resources assets.json --out world.ppp
python -m pocketport verify-resource-pack world.ppp
```

PPPACK1 uses a 12-byte little-endian header (8-byte magic PPPACK1 followed by NUL, uint32 record count), then sorted 48-byte entries (uint32 id, offset, size, CRC32, 32-byte SHA-256), then contiguous payloads. Identical content is stored once. Inputs must be regular files; IDs are nonzero and unique. Limit: 4096 entries per pack, 32 MiB per resource, and less than 2 GiB per pack. Split worlds by region and large resources into smaller logical chunks. The format does not transcode or compress data; use appropriate offline encoders first.

Compile runtime/core/pp_pack.c with the project and include pp_pack.h. Open a private SD or RomFS pack using fopen, call pp_pack_open, obtain the resource size with pp_pack_size, allocate from a bounded pool, then call pp_pack_read with that capacity. Only use the buffer after success. Close the FILE when done. Serialize access to the shared FILE. The reader uses bounds checks and CRC32, not cryptographic authentication; run the host verifier before installation. No automatic asynchronous streaming or cache eviction is provided. Benchmark read and CRC cost on hardware.

### Bounded-memory verified range reads

When only a small part of a resource is needed and a full allocation is not practical, use `pp_pack_read_range(&pack, id, offset, buffer, length)`. The destination must hold at least length bytes. It verifies the CRC32 of the entire resource, including bytes outside the range, with 1 KiB of stack scratch and no heap allocation. A zero-length or out-of-bounds range fails; do not use a destination after any failed read. The same stream serialization contract applies.

This trades I/O for reduced destination memory: every call scans the entire resource. For frequent random access, pack independent chunks or cache a verified resource instead. Both read APIs use a 64-byte CRC lookup table; device timing improvement is not yet measured. The CRC remains an accidental-corruption check, not authentication.

## 2. Model memory before implementing a large world

```json
{
  "target":"new3ds",
  "application_bytes":1000000,
  "budget":{"heap":500000,"linear":400000,"vram":100000},
  "base":{"heap":100000,"linear":100000,"vram":20000},
  "resources":{
    "shared":{"heap":20000,"linear":40000,"vram":0},
    "room_a":{"heap":150000,"linear":100000,"vram":10000},
    "room_b":{"heap":150000,"linear":100000,"vram":10000}
  },
  "scenes":{"a":["shared","room_a"],"b":["shared","room_b"]},
  "transitions":[["a","b"]]
}
```

```sh
python -m pocketport residency-budget memory.json
```

The numbers are illustrative, not hardware grants. Measure the actual application's usable memory and substitute conservative budgets. Heap and linear allocations also compete for the declared shared application budget. VRAM is counted separately. Include render targets, decoder scratch space, stack, allocator fragmentation, audio queues, cache overhead and in-flight uploads. Each scene is a set of resident resource IDs; transitions conservatively hold the union of both scenes, counting shared resources once. Represent distinct simultaneous copies using distinct IDs. Negative headroom identifies the failing pool. The result is arithmetic on supplied estimates, not actual device measurement.

## 3. Engineering routes to investigate, in order of evidence

- Reuse licensed source or a lawful decompilation, preserve the original gameplay core, replace the platform abstraction layer and compile for ARMv6K. If a source renderer is tied to another GPU, translate only evidenced graphics operations into PICA200-compatible vertex/state/texture operations; document unsupported operations.
- For supported legacy binaries, evaluate static recompilation plus a matching platform runtime. Verify precise executable revision, symbols, ISA, relocations, ABI, system services, graphics command semantics and fallback behavior before implementing. Do not assume one recompiler handles all titles, all MIPS dialects or PowerPC. PocketPort's existing IR is not that recompiler.
- If executable recovery is impractical, reconstruct a compatible runtime with legally supplied original resources and reference tests. Label the result as reconstruction rather than a source port.
- Convert textures and geometry on PC: mipmaps, atlases, indexed meshes, quantization, LOD, baked lighting, scene partitioning, collision and animation. Test visual and mechanical parity. Keep collision/script data resident when gameplay needs it.
- Separate fixed simulation tick from presentation cadence, bound catch-up work, never skip gameplay updates merely to improve FPS. Measure frame distribution, game speed, input latency and audio underruns together. Cache stable UI panels and immutable GPU state where measurements justify it.
- Profile I/O and allocation churn, then use bounded read-ahead, shared assets, pooled buffers, generation IDs for scene transitions and loading gates. Start synchronous; add worker scheduling only after ownership, cancellation and synchronization are defined.
- Use devkitARM, libctru, Citro3D, Citro2D, tex3ds, picasso and NDSP; use host C/C++, Python, CMake, Ninja, ffmpeg and Blender when appropriate. Probe capabilities, license and versions before invoking tools. Use Azahar for regression, not hardware timing.
- Compare the same scene, build hash, controls and time interval against an authorized reference. Track boot, menus, movement, collision, combat, streaming, save/load, audio and progression independently. Never label a mesh viewer a finished game.

Platform documentation: [devkitPro](https://devkitpro.org/), [libctru](https://github.com/devkitPro/libctru), [citro3d](https://github.com/devkitPro/citro3d), [tex3ds](https://github.com/devkitPro/tex3ds), [3dbrew](https://www.3dbrew.org/wiki/Main_Page). These are platform references, not bundled dependencies.

## Validation boundary

Seven new host tests passed with synthetic fixtures, including a C99 reader compiled with warnings treated as errors. The published new source/test blob IDs were matched against the local tested files. Full-repository regression, devkitARM cross-compilation, actual asset conversion, emulator and physical hardware validation were not performed for this update. No third-party game code or copyrighted assets were imported.
