#include "pp_pack.h"
#include <string.h>

#define HEADER 12u
#define ENTRY 48u
#define MAX_ENTRIES 4096u
#define MAX_ASSET (32u * 1024u * 1024u)
#define MAX_PACK 0x7fffffffu

typedef struct { uint32_t id, offset, size, crc; } Record;
static uint32_t le32(const unsigned char *b) {
    return (uint32_t)b[0] | ((uint32_t)b[1] << 8) |
           ((uint32_t)b[2] << 16) | ((uint32_t)b[3] << 24);
}
static int at(PPPack *p, uint32_t i, Record *r) {
    unsigned char b[ENTRY];
    if (!p || !p->file || i >= p->count ||
        fseek(p->file, (long)(HEADER + i * ENTRY), SEEK_SET) ||
        fread(b, 1, ENTRY, p->file) != ENTRY) return 0;
    r->id = le32(b); r->offset = le32(b + 4);
    r->size = le32(b + 8); r->crc = le32(b + 12);
    return r->id && r->size && r->size <= MAX_ASSET &&
           r->offset >= HEADER + p->count * ENTRY && r->offset <= p->length &&
           r->size <= p->length - r->offset;
}
int pp_pack_open(PPPack *p, FILE *file) {
    unsigned char h[HEADER];
    long length;
    uint32_t i, prev = 0;
    Record r;
    if (!p) return 0;
    memset(p, 0, sizeof(*p));
    if (!file || fseek(file, 0, SEEK_END) || (length = ftell(file)) < (long)HEADER ||
        (unsigned long)length > MAX_PACK || fseek(file, 0, SEEK_SET) ||
        fread(h, 1, HEADER, file) != HEADER || memcmp(h, "PPPACK1\0", 8)) return 0;
    p->count = le32(h + 8); p->length = (uint32_t)length; p->file = file;
    if (!p->count || p->count > MAX_ENTRIES || HEADER + p->count * ENTRY > p->length) goto bad;
    for (i = 0; i < p->count; ++i) {
        if (!at(p, i, &r) || r.id <= prev) goto bad;
        prev = r.id;
    }
    return 1;
bad:
    memset(p, 0, sizeof(*p)); return 0;
}
static int find(PPPack *p, uint32_t id, Record *r) {
    uint32_t lo = 0, hi;
    if (!p || !p->file || !id) return 0;
    hi = p->count;
    while (lo < hi) {
        uint32_t mid = lo + (hi - lo) / 2;
        if (!at(p, mid, r)) return 0;
        if (r->id == id) return 1;
        if (r->id < id) lo = mid + 1; else hi = mid;
    }
    return 0;
}
int pp_pack_size(PPPack *p, uint32_t id, uint32_t *size) {
    Record r;
    if (!size || !find(p, id, &r)) return 0;
    *size = r.size; return 1;
}
int pp_pack_read(PPPack *p, uint32_t id, void *dst, size_t capacity) {
    Record r;
    uint32_t crc = 0xffffffffu, i, j;
    unsigned char *bytes = dst;
    if (!dst || !find(p, id, &r) || r.size > capacity ||
        fseek(p->file, (long)r.offset, SEEK_SET) || fread(dst, 1, r.size, p->file) != r.size) return 0;
    for (i = 0; i < r.size; ++i) {
        crc ^= bytes[i];
        for (j = 0; j < 8; ++j) crc = (crc >> 1) ^ (0xedb88320u & (0u - (crc & 1u)));
    }
    return (crc ^ 0xffffffffu) == r.crc;
}
