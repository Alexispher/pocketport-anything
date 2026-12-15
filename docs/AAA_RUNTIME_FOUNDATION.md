# AAA runtime foundation — December 14, 2026

This is a reusable runtime foundation, not an implementation of a commercial game's engine. The goal is to remove repeated engineering work for high-complexity ports without claiming universal executable compatibility.

## Implemented: bounded fixed-tick clock

Compile runtime/core/pp_frame.c and include pp_frame.h. Initialize with the original logic tick rate and an explicit maximum updates per presentation cycle. Supply elapsed monotonic microseconds; call take only when ready to actually run one original simulation update.

```c
PPFrame clock;
if (!pp_frame_init(&clock, 60, 4)) return ERROR;
/* Each presentation cycle: */
if (!pp_frame_begin(&clock, elapsed_us)) return ERROR;
while (pp_frame_take(&clock)) {
    game_update_one_tick();
}
if (pp_frame_pending(&clock) == 0) {
    render_if_due();
}
```

The example assumes those engine-specific functions and error codes exist. Integer accumulation avoids rounding a 60 Hz tick to an integer microsecond interval. The cap bounds work per cycle; pending simulation time is retained rather than silently discarded. If debt keeps growing, the system is overloaded: profile and optimize the game, reduce presentation work, and handle audio/input deadlines separately. Do not loop forever skipping presentation without reporting overload. Reset only when intentional pause/resume or a measured clock discontinuity requires a timebase reset. This is not a thread scheduler or a guarantee of full-speed gameplay.

## Implemented: fixed-capacity pinned resource cache

Compile runtime/core/pp_cache.c and include pp_cache.h. Allocate metadata and an aligned storage arena in a measured memory pool; no internal allocation is performed. Every slot has the same capacity. Use separate cache instances for resource-size classes to reduce waste. A cache must have one owner and one stable source; synchronize externally if multiple threads use it.

A loader callback receives the private source, resource ID, destination capacity and output size. It must honor that capacity and not reenter the cache. For the existing indexed resource format:

```c
#include "pp_cache.h"
#include "pp_pack.h"
static int load_pack(void *source, uint32_t id, void *dst,
                     size_t capacity, size_t *size) {
    PPPack *pack = source;
    uint32_t n;
    if (!pp_pack_size(pack, id, &n) || n > capacity ||
        !pp_pack_read(pack, id, dst, capacity)) return 0;
    *size = n;
    return 1;
}
```

On acquire, cache hits pin the slot. A cache miss selects an unpinned empty or least-recently-used slot; it fails when all slots are pinned. Release once per acquire, only after all CPU, GPU or DSP consumers are done. Never access the returned pointer afterward. Before switching packs or changing resource IDs, release every lease, reset the cache, and switch sources. Reset refuses to invalidate pinned buffers. A failed load may evict an unpinned old resource but is never published as a valid new resource. On critical asset failure block the scene transition; do not let the player enter unloaded collision geometry.

The cache is synchronous and generic; the example adapter is illustrative and has not been compiled in this update. There is no automatic asynchronous I/O, GPU upload, DSP fence, thread safety, compression or scene graph. Those belong to a specific runtime integration.

## Engineering playbook derived from failure modes

| Failure class | Required engineering experiment and acceptance test |
| --- | --- |
| Low FPS with audio slowdown | Track actual logic ticks, presented frames, audio queue depth and underruns; protect simulation and audio deadlines, reduce optional draw work first. |
| Repeated SD access in hot path | Count opens/seeks/bytes and latency per frame; cache metadata and batch or prefetch reads; test identical output and worst-case memory. |
| Missing textures after optimization | Capture matching reference camera, material and depth; validate culling, distance, palettes, alpha and texture lifetime; never label visual regression as an optimization. |
| Heavy particles and effects | Separate damage/collision/event effects from cosmetic particles; test overdraw, particle pool caps, baked animation and quality tiers without changing combat semantics. |
| Crashes during map or boss transitions | Keep critical collision, scripts and audio resident; enforce memory budgets and GPU/DSP completion before releasing resources. Test repeated entry/exit and save restore. |
| Incorrect stairs/slopes or endless falling | Compare original speed projected along terrain, collision contacts and grounded state; add falling recovery only when consistent with original gameplay or a clearly labeled diagnostic option. |
| Stuck imports/overlays | Resolve symbols with module identity, exclude self-trampolines where relevant; trace relocations, missing targets and call cycles; compare retained reference functions. |
| Slow native translated code | Measure hotspot counts and cycles, investigate platform-appropriate compiler optimization, PGO from representative routes, safe native function substitutions with differential tests. |
| Lifecycle and save bugs | Test HOME, suspend/resume, close, shutdown, interrupted saves and clean upgrade; ensure worker cancellation, GPU/DSP resource ownership and durable versioned save handling. |
| Installation or region mismatch | Validate input hashes, versions, region, dependency availability, per-step outputs and checksums; keep source inputs and existing saves untouched. Allow private staging folder before SD installation. |
| Input and UI mismatch | Test all contextual actions, prompts, analog dead zones, remapping and calibration on both models; preserve accessibility of every required action. |
| 2D game with managed engine and dense effects | Isolate gameplay behavior from renderer, scripts, animation and GC; evaluate native scene graph, offline atlases, allocation pools, visibility and batched quads. Verify physics, state machines and progression separately. |

## AAA backend milestones

For each architecture, maintain an explicit capability inventory for source format, ISA, ABI, OS services, graphics, audio, input, storage, overlays, timing and memory. Pick a known working source/decompilation route, a verified external lifter with compatible native runtime, or a lawful independently authored reconstruction. Do not invent unsupported instruction or device semantics. Exact unsupported operations are actionable work items. A target must pass an owned fixture, host semantic comparison, native cross-build, emulator interaction, real console performance and actual game progression before declaring support. Modern AAA hardware requirements are not automatically portable, even after assets are reduced.

## Validation performed

The two C modules were compiled on a host with C99, -Wall -Wextra -Werror and undefined-behavior sanitizer. The fixture passed checks for fractional tick accounting, bounded catch-up, retained debt, overflow rejection, reset, shared pins, capacity exhaustion, release validation, failed loads and cache reset. The Python unittest wrapper was separately run successfully. The published six source/test blobs match the tested local copies. Run the focused test using:

```sh
python -m unittest discover -s tests -p test_aaa_runtime.py -v
```

No full-suite baseline/regression, devkitARM cross-build, actual game integration, console benchmark or physical hardware test was performed in this update. No external game source, assets, or code was copied into these modules.
