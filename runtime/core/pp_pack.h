#ifndef PP_PACK_H
#define PP_PACK_H
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/* Caller owns the stream and destination buffer. No heap allocations. */
typedef struct { FILE *file; uint32_t count, length; } PPPack;
int pp_pack_open(PPPack *pack, FILE *file);
/* Returns 1 on success, 0 on missing/corrupt/oversize resource or I/O failure.
 * A failed read may have modified dst. Never consume dst unless it succeeds.
 * Caller serializes access to the shared FILE. */
int pp_pack_size(PPPack *pack, uint32_t id, uint32_t *size);
int pp_pack_read(PPPack *pack, uint32_t id, void *dst, size_t capacity);
#endif
