#include "pp_asset_stream.h"
#include "pp_lz4.h"
#include <string.h>
int pp_asset_stream_load(void *source,uint32_t id,void *dst,size_t capacity,size_t *size) {
    PPAssetStream *s=source;uint32_t n;
    if(!s||!s->pack||!s->scratch||!dst||!size||!pp_pack_size(s->pack,id,&n)||n>s->capacity||
       !pp_pack_read(s->pack,id,s->scratch,s->capacity))return 0;
    size_t bytes=n;
    if(n>=4&&!memcmp(s->scratch,"PPL4",4)) {
        if(n<9)return 0;
        const uint8_t *v=s->scratch+4;
        bytes=(uint32_t)v[0]|(uint32_t)v[1]<<8|(uint32_t)v[2]<<16|(uint32_t)v[3]<<24;
        if(bytes>capacity||!pp_lz4_decode(v+4,n-8,dst,bytes))return 0;
    } else {
        if(bytes>capacity)return 0;
        memcpy(dst,s->scratch,bytes);
    }
    *size=bytes;return 1;
}
int pp_lod_select(const PPLODLevel *l,size_t n,uint64_t d,size_t budget,uint32_t *id) {
    if(!l||!n||n>64||!id)return 0;
    for(size_t i=0;i<n;++i) {
        if(!l[i].id||!l[i].bytes||(i&&(l[i].max_distance2<=l[i-1].max_distance2||l[i].bytes>l[i-1].bytes)))return 0;
        for(size_t j=0;j<i;++j)if(l[j].id==l[i].id)return 0;
    }
    size_t i=0;
    while(i+1<n&&d>l[i].max_distance2)++i;
    while(i<n&&l[i].bytes>budget)++i;
    if(i==n)return 0;
    *id=l[i].id;return 1;
}
