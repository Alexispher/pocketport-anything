#ifndef PP_PSX_GPU_H
#define PP_PSX_GPU_H
#include "pp_draw.h"
/* Normalized GP0 polygon packet, not a rasterizer. XY are signed guest pixel
 * coordinates plus draw offset, UV are raw 0..255 texels, Z is 0.
 * Preserve guest CLUT/page and blend metadata; do not substitute generic
 * alpha blending for PS1 semi-transparency or mask-bit semantics. */
typedef struct {
    PPVertex vertices[6];
    size_t count;
    unsigned textured, gouraud, semi, raw_texture;
    uint16_t clut, page;
} PPPsxPolygon;
/* Input words are host-endian, exactly one complete packet. No partial output. */
int pp_psx_polygon(const uint32_t *words, size_t n, int xoff, int yoff, PPPsxPolygon *out);
/* Decode one PS1 texel; RGB expanded to 8-bit. Zero is transparent.
 * STP is separate from opacity and must be interpreted with the draw mode. */
void pp_psx_texel(uint16_t value, uint8_t rgba[4], unsigned *stp);
#endif
