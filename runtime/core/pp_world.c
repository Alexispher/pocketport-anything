#include "pp_world.h"
static uint64_t delta(int32_t a,int32_t b) {
    int64_t d=(int64_t)a-b;
    return (uint64_t)(d<0?-d:d);
}
static uint64_t dist(int32_t a,int32_t b,int32_t x,int32_t y) {
    uint64_t dx=delta(a,x),dy=delta(b,y);
    return dx>dy?dx:dy;
}
int pp_world_plan(const PPWorldChunk *c,size_t n,int32_t x,int32_t y,
                  uint32_t required,uint32_t retain,uint64_t budget,
                  uint32_t *load,size_t lc,size_t *ln,
                  uint32_t *evict,size_t ec,size_t *en) {
    if(!ln||!en||ln==en) return -1;
    *ln=*en=0;
    if((n&&!c)||(lc&&!load)||(ec&&!evict)||required>retain||n>4096) return -1;
    uint64_t used=0;
    size_t l=0,e=0;
    for(size_t i=0;i<n;i++) {
        if(!c[i].bytes||c[i].resident>1) return -1;
        for(size_t j=0;j<i;j++) if(c[i].id==c[j].id) return -1;
        uint64_t d=dist(c[i].x,c[i].y,x,y);
        if(d<=required) {
            if(c[i].bytes>budget-used) return 1;
            used+=c[i].bytes;
            if(!c[i].resident) l++;
        }
    }
    if(l>lc) return -1;
    /* Prefer retaining existing near-ring chunks, in input order. */
    uint64_t retained=used;
    for(size_t i=0;i<n;i++) {
        if(!c[i].resident) continue;
        uint64_t d=dist(c[i].x,c[i].y,x,y);
        if(d<=required) continue;
        if(d<=retain && c[i].bytes<=budget-retained) retained+=c[i].bytes;
        else e++;
    }
    if(e>ec) return -1;
    l=e=0; retained=used;
    for(size_t i=0;i<n;i++) {
        uint64_t d=dist(c[i].x,c[i].y,x,y);
        if(d<=required&&!c[i].resident) load[l++]=c[i].id;
        if(c[i].resident&&d>required) {
            if(d<=retain&&c[i].bytes<=budget-retained) retained+=c[i].bytes;
            else evict[e++]=c[i].id;
        }
    }
    *ln=l; *en=e;
    return 0;
}
int pp_entity_due(const PPEntity *e,int32_t x,int32_t y,
                  uint32_t near_radius,uint32_t mid_radius,uint64_t tick) {
    if(!e||near_radius>mid_radius||e->critical>1) return -1;
    if(e->critical) return 1;
    uint64_t d=dist(e->x,e->y,x,y);
    unsigned period=d<=near_radius?1:d<=mid_radius?2:4;
    return ((tick%period+e->id%period)%period)==0;
}
