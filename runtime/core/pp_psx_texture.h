#ifndef PP_PSX_TEXTURE_H
#define PP_PSX_TEXTURE_H
#include <stdint.h>
#define PP_PSX_VRAM_WORDS (1024u*512u)
/* 1 MiB VRAM, word-addressed; page and CLUT as GP0 packet fields.
 * window = GP0(E2) low 20 bits. Returns original BGR555/STP word. */
int pp_psx_sample(const uint16_t *vram, uint16_t page, uint16_t clut,
                  uint32_t window, uint8_t u, uint8_t v, uint16_t *texel);
/* Reference pixel math only: 5-bit channels, no dithering. Returns 0 when
 * texel is transparent or mask check rejects the destination. */
int pp_psx_pixel(uint16_t bg,uint16_t texel,uint8_t r,uint8_t g,uint8_t b,
                 unsigned raw,unsigned semi,unsigned mode,unsigned check_mask,
                 unsigned set_mask,uint16_t *out);
#endif
