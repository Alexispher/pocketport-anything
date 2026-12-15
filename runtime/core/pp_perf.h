#ifndef PP_PERF_H
#define PP_PERF_H
#include <stddef.h>
#include <stdint.h>
/* Original caller-owned utilities; no allocation, I/O, GPU or threading.
 * State key must cover every draw-state dependency; barrier prevents merging.
 * Use only for adjacent draws explicitly marked safe to merge. */
typedef struct { uint32_t state, first, count; unsigned merge_safe; } PPDrawRange;
int pp_merge_draw_ranges(const PPDrawRange *in, size_t n, PPDrawRange *out, size_t capacity, size_t *written);
/* Plan one synchronous prefetch batch. Required jobs first, then increasing
 * priority; caller supplies unique IDs and handles actual residency/I/O.
 * Return 1 if required work does not fit; publish no schedule in that case. */
typedef struct { uint32_t id, bytes, priority; unsigned required; } PPStreamJob;
int pp_plan_stream(const PPStreamJob *jobs, size_t n, uint64_t byte_budget,
                   uint32_t *ids, size_t capacity, size_t *written);
#endif
