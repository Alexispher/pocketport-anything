# Performance Engineering: cycle 2

## Telemetry

Use runtime/core/pp_telemetry.h and .c. Allocate a fixed caller-owned sample array; initialize with pp_tick_frequency() on 3DS (the system tick clock, not the boosted CPU rate). Collect pp_tick_now() deltas around existing stages, set the presence mask, then push once per frame. Export CSV outside the hot path, after capture stops; the caller owns the FILE and must use C numeric locale. The ring overwrites old samples and counts dropped records. Do not read/write the ring concurrently.

Measure existing C3D_FrameSync waits as wait_ms, not GPU execution; do not insert a new synchronization solely for measurement. Where available C3D_GetDrawingTime reports GPU drawing time; align it to the correct frame and convert milliseconds to tick units before marking gpu present. CPU stage deltas are wall time, not CPU utilization. Do not sum overlapping stages. Optional metrics remain blank. The output is directly accepted by perf-diagnose; for memory, phases and other counters extend the capture at the application boundary.

## Core 1 worker

runtime/3ds/pp_worker.h/.c provides an explicit one-job joinable libctru worker, with previous APT CPU quota restoration. It requests 1–30 percent on system core 1, not a dedicated full core; availability and speed depend on environment. Never use concurrently with another quota owner. Caller keeps job storage alive until successful join; start failure can use a synchronous fallback after quota restoration. Join returns 1 if not joined; retry, do not release memory. -3 means quota restoration failed; retry join. Worker tasks must return, avoid GPU/APT calls, and own or synchronize their input/output buffers and I/O. Join before suspend/exit and do not block indefinitely on a worker with unsafe dependencies. This helper is not a thread pool or an asynchronous SD subsystem. Integrate the existing pp_plan_stream and pp_visibility with immutable snapshots and measured workloads, not blindly; core-1 overhead may exceed benefit.

## Visual mesh LOD

Build the original adapter scripts/meshopt_ppmg.cpp against reviewed meshoptimizer v0.25, commit 6daea4695c48338363b08022d2fb15deaef6ac09. For example (from repository root on host):

    c++ -O2 -std=c++17 -I /private/meshoptimizer/src scripts/meshopt_ppmg.cpp /private/meshoptimizer/src/*.cpp -o /private/ppa-meshopt
    pocketport mesh-lod model.ppmg --tool /private/ppa-meshopt --triangles 1000 --error 0.01 --out lod.ppmg --execute-trusted-tools
    pocketport mesh-compact lod.ppmg --out lod-compact.ppmg

No upstream code bundled. The adapter requests attribute-aware simplification using normals and UVs, locks topological border vertices and coincident positions with different attributes, and checks the returned boundary edges and locked vertices. It may stop above the target. Reject unsupported topology and invalid results; original vertices remain unchanged and original collision must be retained. This is not a proof of exact visual appearance or topology equivalence. Review silhouettes, UV seams, normals and the actual 240p render; use different error/LOD thresholds per asset. The subprocess is explicitly trusted, not sandboxed. No automatic game conversion.

References: https://github.com/devkitPro/libctru/blob/master/libctru/include/3ds/thread.h ; https://github.com/devkitPro/libctru/blob/master/libctru/include/3ds/os.h ; https://github.com/devkitPro/citro3d/blob/master/include/c3d/renderqueue.h ; https://www.3dbrew.org/wiki/APT:SetApplicationCpuTimeLimit ; https://github.com/zeux/meshoptimizer/tree/6daea4695c48338363b08022d2fb15deaef6ac09 .

CI attempts a real pinned upstream build and a synthetic planar grid reduction, checking boundary preservation and actual triangle reduction. This is not a commercial game visual test.
