#ifndef PP_ARENA_H
#define PP_ARENA_H
#include <stddef.h>
#include <stdint.h>
/* A region has an explicit budget and backing storage selected by the platform:
 * heap/FCRAM, linear GPU-compatible FCRAM, or VRAM. No migration or fallback. */
typedef enum { PP_REGION_FCRAM,PP_REGION_LINEAR,PP_REGION_VRAM } PPRegion;
typedef struct {
    uint8_t *data;size_t capacity,used,peak;
    uint64_t generation;PPRegion region;
} PPArena;
typedef struct { size_t used;uint64_t generation; } PPArenaMark;
int pp_arena_init(PPArena *a,void *storage,size_t bytes,size_t budget,PPRegion region);
void *pp_arena_alloc(PPArena *a,size_t bytes,size_t alignment);
PPArenaMark pp_arena_mark(const PPArena *a);
int pp_arena_rewind(PPArena *a,PPArenaMark mark);
int pp_arena_reset(PPArena *a);
/* Fixed-stride slots, generation handles reject stale/double release. Caller
 * owns independent metadata and data; generation never wraps. */
typedef struct { uint64_t generation;unsigned live; } PPSlotMeta;
typedef struct { uint32_t index;uint64_t generation; } PPHandle;
typedef struct {
    uint8_t *data; PPSlotMeta *meta;
    size_t count,stride,live,peak,cursor;
} PPFixedPool;
int pp_pool_init(PPFixedPool *p,void *data,size_t bytes,PPSlotMeta *meta,size_t count,size_t stride);
void *pp_pool_acquire(PPFixedPool *p,PPHandle *handle);
void *pp_pool_get(const PPFixedPool *p,PPHandle handle);
int pp_pool_release(PPFixedPool *p,PPHandle handle);
#endif
