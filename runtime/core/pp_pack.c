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
/* A 64-byte lookup table replaces eight bit iterations per byte. */
static uint32_t crc_update(uint32_t crc, const unsigned char *data, size_t n) {
    static const uint32_t table[16] = {
        0x00000000u, 0x1db71064u, 0x3b6e20c8u, 0x26d930acu,
        0x76dc4190u, 0x6b6b51f4u, 0x4db26158u, 0x5005713cu,
        0xedb88320u, 0xf00f9344u, 0xd6d6a3e8u, 0xcb61b38cu,
        0x9b64c2b0u, 0x86d3d2d4u, 0xa00ae278u, 0xbdbdf21cu
    };
    while (n--) {
        crc ^= *data++;
        crc = (crc >> 4) ^ table[crc & 15u];
        crc = (crc >> 4) ^ table[crc & 15u];
    }
    return crc;
}
int pp_pack_read(PPPack *p, uint32_t id, void *dst, size_t capacity) {
    Record r;
    if (!dst || !find(p, id, &r) || r.size > capacity ||
        fseek(p->file, (long)r.offset, SEEK_SET) || fread(dst, 1, r.size, p->file) != r.size) return 0;
    return (crc_update(0xffffffffu, dst, r.size) ^ 0xffffffffu) == r.crc;
}
int pp_pack_read_range(PPPack *p, uint32_t id, uint32_t offset,
                       void *dst, size_t length) {
    Record r;
    unsigned char scratch[1024];
    unsigned char *out = dst;
    uint32_t pos = 0, end, crc = 0xffffffffu;
    if (!dst || !length || !find(p, id, &r) || offset > r.size ||
        length > r.size - offset ||
        fseek(p->file, (long)r.offset, SEEK_SET)) return 0;
    end = offset + (uint32_t)length;
    /* Verify the entire payload, including bytes outside the requested range. */
    while (pos < r.size) {
        uint32_t n = r.size - pos, lo, hi;
        if (n > sizeof scratch) n = sizeof scratch;
        if (fread(scratch, 1, n, p->file) != n) return 0;
        crc = crc_update(crc, scratch, n);
        lo = offset > pos ? offset : pos;
        hi = end < pos + n ? end : pos + n;
        if (lo < hi) memcpy(out + (lo - offset), scratch + (lo - pos), hi - lo);
        pos += n;
    }
    return (crc ^ 0xffffffffu) == r.crc;
}
