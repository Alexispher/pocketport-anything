#include "pp_render_batch.h"
#include <string.h>
int pp_batch_init(PPBatch *b,PPVertex *v,size_t vc,PPBatchRange *r,size_t rc) {
    if(!b||!v||!r||!vc||vc>65535||!rc||rc>vc/3) return 0;
    *b=(PPBatch){v,r,vc,rc,0,0}; return 1;
}
void pp_batch_reset(PPBatch *b) { if(b) b->vertex_count=b->range_count=0; }
int pp_batch_submit(PPBatch *b,const PPVertex *v,size_t count,uint32_t m) {
    if(!b||!v||!count||count%3||count>b->vertex_capacity-b->vertex_count) return 0;
    int merge=b->range_count && b->ranges[b->range_count-1].material==m;
    if(!merge && b->range_count>=b->range_capacity) return 0;
    memmove(b->vertices+b->vertex_count,v,count*sizeof(*v));
    if(merge) b->ranges[b->range_count-1].count+=count;
    else b->ranges[b->range_count++]=(PPBatchRange){b->vertex_count,count,m};
    b->vertex_count+=count; return 1;
}
static unsigned morton(unsigned x,unsigned y) {
    unsigned v=0;
    for(unsigned bit=0;bit<3;++bit)
        v|=((x>>bit)&1u)<<(2*bit),v|=((y>>bit)&1u)<<(2*bit+1);
    return v;
}
int pp_texture_rgba8(const uint8_t *src,size_t sl,uint8_t *dst,size_t dl,unsigned w,unsigned h) {
    if(!src||!dst||src==dst||w<8||h<8||w>1024||h>1024||(w&(w-1))||(h&(h-1))) return 0;
    size_t need=(size_t)w*h*4;
    if(sl!=need||dl<need) return 0;
    for(unsigned y=0;y<h;++y) for(unsigned x=0;x<w;++x) {
        size_t i=((size_t)y*w+x)*4;
        size_t j=((size_t)(y/8)*(w/8)*64+(x/8)*64+morton(x&7,y&7))*4;
        for(unsigned k=0;k<4;++k) dst[j+k]=src[i+3-k];
    }
    return 1;
}
