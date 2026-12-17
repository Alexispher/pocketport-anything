# Gameplay session diagnostics

Use this read-only tool for progressive slowdown after retry/restart, crowded scenes,
expensive transparent effects, changing rendering resolution, and slow HOME/sleep transitions.

```sh
python -m pocketport perf-session /private/session.csv --target-fps 30 --lifecycle-budget-ms 1000
```

Record the exact binary SHA-256, model, clock settings, stereo setting, SD card and route separately.
Instrument the actual engine; this command does not capture telemetry or change game code.

## CSV contract

Required columns: kind,at_ms,phase,cycle,frame_ms. UTF-8, chronological monotonic
milliseconds from one clock; at most 4 MiB and 50,000 rows.
For kind=frame, phase is a reproducible workload label, cycle is a nondecreasing
integer (increment on restart/retry), frame_ms is positive active-frame duration.
Optional numeric columns: heap_free_kb, linear_free_kb, vram_free_kb, effect_ms,
entity_ms, gpu_ms, wait_ms, stream_ms, entity_count, render_scale (positive ratio).
Leave unmeasured values blank, not zero. Never include time intentionally suspended
in active-frame duration. Timings may overlap and must not be summed.

Lifecycle rows have kind=suspend_request,suspend_ready,resume_request,resume_ready
and at_ms only; leave all frame fields blank. Mark ready only when the application
has actually reached its safe quiescent/usable state. The tool pairs explicit
events, flags unfinished/unmatched events, and excludes time between suspension
and resume from transition latency. The budget is a user policy, not a hardware guarantee.

```csv
kind,at_ms,phase,cycle,frame_ms,heap_free_kb,effect_ms,entity_count,render_scale
frame,0,arena,0,30,4096,8,30,1
suspend_request,1000,,,,,,,
suspend_ready,1100,,,,,,,
resume_request,8000,,,,,,,
resume_ready,8300,,,,,,,
frame,8330,arena,0,30,4096,8,30,1
```

## How to use the findings

- Repeat the same scene and input for at least three cycles with at least 30
  frames each. A monotonic p95 rise of at least 20% and 5 ms, or free-memory
  median decline of at least 10% and 256 KiB, is a candidate only.
  Audit ownership of textures, audio buffers, scene objects, threads and caches
  across retries; check that GPU/DSP work has completed before freeing resources.
- Compare matched workload phases for transparent effects, fog/particles and
  crowds. Measure effect and entity update times independently. A candidate
  requires at least three slow frames, 80% measurement coverage and median
  slow-frame stage cost at least half the frame budget. Try order-safe batching
  or presentation-only culling/LOD, not dropping simulation, collision or events.
- Log render_scale (1 = reference resolution); compare fixed settings and screenshots.
  Check render-target dimensions, texture sampling, UVs and stereo passes; the
  analyzer reports observed values, not visual correctness.
- For slow lifecycle transitions, instrument actual platform callbacks, stop new
  submissions, use bounded worker handoffs, finish outstanding GPU/audio work
  and resume clocks safely. Do not spin or block indefinitely in a callback.
  Use the engine's existing ownership and platform contracts, and verify on hardware.
- Repeat the same route after one change. Verify saves, game speed, visual fidelity,
  audio, controls and progression independently. A successful host test does not
  establish native hardware performance.

No external game code, assets, automatic fixes or hardware performance claims.
