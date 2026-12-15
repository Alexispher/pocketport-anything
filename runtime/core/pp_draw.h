#ifndef PP_DRAW_H
#define PP_DRAW_H
#include <stddef.h>
#include <stdint.h>
/* Canonical triangle vertices; position/UV/color in separate float attributes.
 * Caller provides transformed vertices, validated texture and GPU buffer lifetime. */
typedef struct { float x,y,z,u,v,r,g,b,a; } PPVertex;
/* Convert indexed triangle list to a bounded nonindexed stream. No heap allocation.
 * Input and output buffers must not overlap. Returns 0 without writing on error. */
int pp_draw_expand(const PPVertex *v, size_t nv, const uint16_t *indices,
                   size_t ni, PPVertex *out, size_t cap);
#endif
