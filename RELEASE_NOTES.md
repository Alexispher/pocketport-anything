# PocketPort Anything v0.6.0 — Native Function Pipeline

Native engineering release: machine-code function translation, graphics, asset streaming and reproducible 3DSX delivery.

| Area | Delivered |
| --- | --- |
| ARM64 / x86-64 | Shared typed function IR, control-flow graphs, arithmetic, memory, flags, checked direct/indirect calls, integer ABI and scalar FP |
| MIPS | MIPS32 likely/delay slots, HI/LO, finite COP1, indirect dispatch, explicit overlay relocations, retained PS1 backend |
| Graphics | Linear vertex pool, ordered material batches, RGBA8 PICA packing, textured top-screen fixture and independent HUD, configurable input |
| Assets | Verified pack ranges, LZ4 block reader and pack cache, meshoptimizer LOD and distance/budget selection |
| Runtime | Bounded arenas, generation-safe pools, Core 1 worker and matched CPU workload, frame and memory CSV rings |
| Delivery | Three-ISA CLI function project/build, generated C99, input/asset hashes, native artifacts and emulator smoke, original Star Catcher scoring integration |

**Host:** 302 local regression tests passed. **Hardware certification:** `UNVERIFIED_ON_HW`.

The release publishing workflow requires successful host, native and Azahar jobs and the independent parsing/native scene workflow for the exact main commit. It attaches the actual CI-built homebrew fixtures, Python wheel and source distribution, evidence reports and SHA256SUMS.txt. The artifacts exercise supported functions and owned test scenes, not commercial-game compatibility.
