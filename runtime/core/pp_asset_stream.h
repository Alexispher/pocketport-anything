#ifndef PP_ASSET_STREAM_H
#define PP_ASSET_STREAM_H
#include "pp_pack.h"
#include "pp_cache.h"
/* PPE2: resource bytes are either raw or a PPL4 header and raw LZ4 block.
 * A failed load never becomes visible in the cache. Scratch is separate. */
typedef struct { PPPack *pack; uint8_t *scratch;size_t capacity; } PPAssetStream;
int pp_asset_stream_load(void *source,uint32_t id,void *dst,size_t capacity,size_t *size);
/* Sorted near-to-far LODs with nonincreasing bytes; degrade to a coarser LOD
 * if the preferred level is outside residency budget. Distances are squared. */
typedef struct { uint32_t id;uint64_t max_distance2;size_t bytes; } PPLODLevel;
int pp_lod_select(const PPLODLevel *levels,size_t count,uint64_t distance2,size_t budget,uint32_t *id);
#endif
