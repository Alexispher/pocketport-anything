#ifndef PP_WORLD_H
#define PP_WORLD_H
#include <stddef.h>
#include <stdint.h>
/* Original allocation-free spatial and entity helpers. Coordinates in caller-defined
 * units. Distances are Chebyshev (square grid), not Euclidean. */
typedef struct { uint32_t id, bytes; int32_t x,y; unsigned resident; } PPWorldChunk;
typedef struct { uint32_t id; int32_t x,y; unsigned critical; } PPEntity;
/* Required radius first; retain a wider resident ring to avoid boundary churn.
 * Outputs are independent caller-owned arrays, no alias with input.
 * Return 1 if required bytes cannot fit; output counts zero on any failure.
 * The caller performs actual I/O, eviction, pinning and collision readiness. */
int pp_world_plan(const PPWorldChunk *chunks, size_t n, int32_t x, int32_t y,
                  uint32_t required, uint32_t retain, uint64_t budget,
                  uint32_t *load, size_t load_cap, size_t *load_n,
                  uint32_t *evict, size_t evict_cap, size_t *evict_n);
/* Critical entities always run; near/mid/far noncritical entities run every
 * 1/2/4 ticks, respectively, staggered by stable ID. Never use for mandatory
 * physics, authoritative networking, timers or progression. */
int pp_entity_due(const PPEntity *e, int32_t x, int32_t y,
                  uint32_t near_radius, uint32_t mid_radius, uint64_t tick);
#endif
