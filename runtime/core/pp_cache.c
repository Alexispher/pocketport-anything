#include "pp_cache.h"
#include <string.h>
int pp_cache_init(PPCache *c, PPSlot *slots, size_t count, void *data, size_t bytes, size_t stride) {
    if (!c || !slots || !data || !count || !stride || count > SIZE_MAX / sizeof(*slots) || count > bytes / stride) return 0;
    memset(slots, 0, count * sizeof(*slots));
    *c = (PPCache){slots, data, count, stride, 0};
    return 1;
}
int pp_cache_acquire(PPCache *c, uint32_t id, PPLoad load, void *source, const void **data, size_t *size) {
    size_t i, victim = SIZE_MAX, loaded = 0;
    if (!c || !c->slots || !id || !load || !data || !size || c->clock == UINT64_MAX) return 0;
    *data = NULL; *size = 0;
    for (i = 0; i < c->count; ++i) {
        PPSlot *s = &c->slots[i];
        if (s->id == id) {
            if (s->pins == UINT32_MAX) return 0;
            ++s->pins; s->used = ++c->clock;
            *data = c->data + i * c->stride; *size = s->size;
            return 1;
        }
        if (!s->pins && (victim == SIZE_MAX || !s->id || (c->slots[victim].id && s->used < c->slots[victim].used))) victim = i;
    }
    if (victim == SIZE_MAX) return 0;
    PPSlot *s = &c->slots[victim];
    *s = (PPSlot){0};
    unsigned char *dst = c->data + victim * c->stride;
    if (!load(source, id, dst, c->stride, &loaded) || !loaded || loaded > c->stride) return 0;
    *s = (PPSlot){id, 1, ++c->clock, loaded};
    *data = dst; *size = loaded;
    return 1;
}
int pp_cache_release(PPCache *c, uint32_t id) {
    size_t i;
    if (!c || !c->slots || !id) return 0;
    for (i = 0; i < c->count; ++i) if (c->slots[i].id == id && c->slots[i].pins) {
        --c->slots[i].pins; return 1;
    }
    return 0;
}
int pp_cache_reset(PPCache *c) {
    size_t i;
    if (!c || !c->slots) return 0;
    for (i = 0; i < c->count; ++i) if (c->slots[i].pins) return 0;
    memset(c->slots, 0, c->count * sizeof(*c->slots)); c->clock = 0;
    return 1;
}
