#ifndef PP_LZ4_H
#define PP_LZ4_H
#include <stddef.h>
#include <stdint.h>
/* Raw LZ4 block, no frame/dictionary. Buffers must not overlap.
 * Returns 1 iff the complete input produces exactly expected bytes.
 * Output is unspecified on failure, so do not publish a failed buffer. */
int pp_lz4_decode(const uint8_t *src,size_t length,uint8_t *dst,size_t expected);
#endif
