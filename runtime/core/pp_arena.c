#include "pp_arena.h"
#include <string.h>
int pp_arena_init(PPArena *a,void *data,size_t bytes,size_t budget,PPRegion region) {
    if(!a||!data||!budget||budget>bytes||(unsigned)region>PP_REGION_VRAM||
       (uintptr_t)data>UINTPTR_MAX-budget) return 0;
    *a=(PPArena){data,budget,0,0,1,region};return 1;
}
void *pp_arena_alloc(PPArena *a,size_t n,size_t align) {
    if(!a||!a->data||!n||!align||(align&(align-1))||a->used>a->capacity) return NULL;
    uintptr_t at=(uintptr_t)a->data+a->used;
    size_t pad=(size_t)((0-at)&(align-1));
    if(pad>a->capacity-a->used||n>a->capacity-a->used-pad)return NULL;
    a->used+=pad;void *p=a->data+a->used;a->used+=n;
    if(a->used>a->peak)a->peak=a->used;
    return p;
}
PPArenaMark pp_arena_mark(const PPArena *a) {
    return a?(PPArenaMark){a->used,a->generation}:(PPArenaMark){0,0};
}
int pp_arena_rewind(PPArena *a,PPArenaMark m) {
    if(!a||m.generation!=a->generation||m.used>a->used||a->generation==UINT64_MAX)return 0;
    a->used=m.used;++a->generation;return 1;
}
int pp_arena_reset(PPArena *a) {
    if(!a||a->generation==UINT64_MAX)return 0;
    a->used=0;++a->generation;return 1;
}
int pp_pool_init(PPFixedPool *p,void *data,size_t bytes,PPSlotMeta *m,size_t n,size_t stride) {
    if(!p||!data||!m||!n||n>UINT32_MAX||n>SIZE_MAX/sizeof(*m)||!stride||n>bytes/stride) return 0;
    memset(m,0,n*sizeof(*m));*p=(PPFixedPool){data,m,n,stride,0,0,0};return 1;
}
void *pp_pool_acquire(PPFixedPool *p,PPHandle *h) {
    if(!p||!h||!p->count||p->live>=p->count)return NULL;
    for(size_t n=0;n<p->count;++n) {
        size_t i=p->cursor;
        p->cursor=(i+1==p->count)?0:i+1;
        PPSlotMeta *m=&p->meta[i];
        if(m->live||m->generation==UINT64_MAX)continue;
        ++m->generation;m->live=1;
        if(++p->live>p->peak)p->peak=p->live;
        *h=(PPHandle){(uint32_t)i,m->generation};
        return p->data+i*p->stride;
    }
    return NULL;
}
void *pp_pool_get(const PPFixedPool *p,PPHandle h) {
    if(!p||h.index>=p->count||!p->meta[h.index].live||p->meta[h.index].generation!=h.generation)return NULL;
    return p->data+(size_t)h.index*p->stride;
}
int pp_pool_release(PPFixedPool *p,PPHandle h) {
    if(!pp_pool_get(p,h))return 0;
    p->meta[h.index].live=0;--p->live;return 1;
}
