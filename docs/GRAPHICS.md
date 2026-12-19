# Graphics engineering

| Capability | Implementation | Evidence |
| --- | --- | --- |
| Separate screen targets | Citro3D top scene and bottom HUD | Native graphics build and Azahar capture |
| Vertex pools and batching | Reusable linear buffers, ordered draw ranges and material keys | C regressions and native fixture |
| Texture conversion | PNG, DDS BC1/BC3, tex3ds, RGBA8 Morton packing | Host codec tests and native texture path |
| Geometry | PPMG v1 codec and native C reader, OBJ import and meshoptimizer LOD | Host tests and pinned optimizer adapter |
| Controls | D-Pad, Circle Pad, C-Stick, touch and optional gyro | C input tests and native sources |

Use [Citro3D](https://github.com/devkitPro/citro3d), [Citro2D](https://github.com/devkitPro/citro2d) and [PICA200 reference](https://www.3dbrew.org/wiki/GPU/Pitfalls) for renderer work. Arbitrary modern shader translation, complete material systems, skeletal animation and per-game lighting are research tracks. Preserve original collision data when reducing visual geometry.
