# Supported inputs and target evidence

| Operation | Implemented | Evidence boundary |
| --- | --- | --- |
| Inventory and routing | Local hashes, platform and engine clues, scoped source discovery | Route research |
| Static translation | ARM64/x86-64 typed function IR and MIPS32/R3000A portable C99 | Differential host and native function fixtures |
| Geometry and assets | PPMG, DDS BC1/BC3, PNG, tex3ds, LZ4, indexed packs | Host codec tests and native asset pipeline |
| Native rendering and input | Citro3D/PICA200 pools, texture packing, separate screen targets, configurable controls | Graphics benchmark and Azahar capture |
| Runtime | Arenas, cache, scheduling, scene gate and telemetry | Host and native performance fixture |
| Source adaptation | Bounded C/C++ scan, isolated import with SHA-256, reviewed adapters | Explicit trusted source/build contract |
| Delivery | devkitARM projects, 3DSX magic/hash and emulator smoke | Target-specific build/launch evidence |

The [Game & Target Compatibility matrix](../README.md#game--target-compatibility) identifies the tested targets. Physical certification is tracked separately. See [source engineering](SOURCE_PORTING.md), [function translation](FUNCTION_PIPELINE.md), [dual screens](DUAL_SCREEN.md) and [validation](VALIDATION.md).
