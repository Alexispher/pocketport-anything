# Game Developer Toolkit — December 16, 2026

Original MIT C99 helpers for both original games and ports. Design references:
[bukovinianforest/DarkSouls3DS](https://github.com/bukovinianforest/DarkSouls3DS)
documents distance-based AI, resource residency and native streaming;
[oneup03/rt64-3ds](https://github.com/oneup03/rt64-3ds) documents separate memory
and rendering budgets. No upstream source copied. These helpers are independent
of game formats and may be used with libctru, Citro3D, Citro2D or host engines.

Compile runtime/core/pp_world.c and include pp_world.h. pp_world_plan calculates
required loads and eligible evictions for a square chunk grid, keeping a wider
resident ring where capacity permits. IDs must be unique. Budget is total chunk
payload residency, not actual heap or per-frame SD throughput; use pp_plan_stream
for the separate I/O budget and pp_cache for ownership. Never evict a pinned
resource; apply a loading gate until collision-critical chunks are present.
Use disjoint caller-owned buffers. The algorithm is bounded to 4096 entries
and O(n²) duplicate validation, so call on region transitions rather than each
frame; optional retained chunks are chosen in supplied order. No optional
prefetch or I/O is performed by this helper.

pp_entity_due staggers optional visual/AI planning work with stable entity IDs.
Critical entities always run. Do not throttle authoritative simulation, input,
collision, network state, progression, timers or combat correctness. Preserve
elapsed simulation time in the caller and measure behavioral equivalence.

Examples: open worlds (WoW-like, GTA-like, Skyrim-like); room streaming and NPC
updates (RE4-like); original homebrew. No specific commercial game is claimed
compatible. The existing performance fixture now checks both helpers on host
and native emulator, with separate negative contract tests in CI. Results
pending on this revision; physical FPS improvements unmeasured.
