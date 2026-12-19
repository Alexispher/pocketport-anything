#ifndef PP_RENDER_BATCH_H
#define PP_RENDER_BATCH_H
#include "pp_draw.h"
/* All storage caller-owned, no reallocations; material is caller key.
 * Adjacent equal material submissions merge, never reorder translucent draws. */
typedef struct { size_t first,count; uint32_t material; } PPBatchRange;
typedef struct {
    PPVertex *vertices;
    PPBatchRange *ranges;
    size_t vertex_capacity,range_capacity,vertex_count,range_count;
} PPBatch;
int pp_batch_init(PPBatch *b,PPVertex *vertices,size_t vertex_capacity,
                  PPBatchRange *ranges,size_t range_capacity);
void pp_batch_reset(PPBatch *b);
int pp_batch_submit(PPBatch *b,const PPVertex *vertices,size_t count,uint32_t material);
/* Input: tightly packed RGBA8 in caller row order. Output: PICA200 RGBA8
 * ABGR bytes in 8x8 Morton tiles; size must be power-of-two 8..1024. */
int pp_texture_rgba8(const uint8_t *src,size_t src_len,uint8_t *dst,size_t dst_len,
                     unsigned width,unsigned height);
#endif
