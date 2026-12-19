# Native porting architecture

Authorized inputs are inspected and hashed, then routed into source engineering,
external recompilation, scoped machine-code lifting or data conversion. Generated
portable C99 and verified assets connect to the reusable runtime and the native
libctru/Citro3D frontend. devkitARM builds produce 3DSX artifacts with logs and
hashes. Emulator observations and physical measurements are separate evidence.

| Component | Implementation |
| --- | --- |
| Source and inventory | `pocketport.inventory`, `pocketport.planning`, `pocketport.source_port`, `pocketport.port_build` |
| Translation | `pocketport.translation`, `pocketport.function_ir`, `pocketport.function_c`, `pocketport.mips_memory` |
| Assets | `pocketport.assets`, `pocketport.mesh`, `pocketport.dds`, `pocketport.texture_gpu`, `pocketport.mesh_lod` |
| Native runtime | `runtime/core` fixed pools, scenes, pack reader, streaming, memory and telemetry |
| Graphics and input | `runtime/3ds`, `runtime/ui`, `runtime/platform` |
| Delivery | `pocketport.function_project`, `pocketport.build`, native Makefiles and CI |

The machine-code lifters use explicit guest memory and ABI contracts. The
source build harness links generated C and a neutral adapter; the graphics
benchmark owns the independent rendering path. External game source remains
isolated and separately licensed. See [function pipeline](FUNCTION_PIPELINE.md),
[source porting](SOURCE_PORTING.md), and [resource pipeline](RESOURCE_PIPELINE.md).
