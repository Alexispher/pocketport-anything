#ifndef PP_CACHE_H
#define PP_CACHE_H
#include <stddef.h>
#include <stdint.h>
/* Synchronous single-owner cache with caller-provided storage. No heap allocation.
 * Each acquire must be paired with release before the buffer can be reused.
 * IDs are scoped to one source; reset before switching packs. */
typedef struct { uint32_t id, pins; uint64_t used; size_t size; } PPSlot;
typedef int (*PPLoad)(void *source, uint32_t id, void *dst, size_t capacity, size_t *size);
typedef struct { PPSlot *slots; unsigned char *data; size_t count, stride; uint64_t clock; } PPCache;
int pp_cache_init(PPCache *c, PPSlot *slots, size_t count, void *data, size_t bytes, size_t stride);
int pp_cache_acquire(PPCache *c, uint32_t id, PPLoad load, void *source, const void **data, size_t *size);
int pp_cache_release(PPCache *c, uint32_t id);
int pp_cache_reset(PPCache *c);
#endif
