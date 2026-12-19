/* Experimental native adapter; requires devkitARM/libctru/citro3d. */
#include "pp_pica.h"
int pp_pica_draw(const PPVertex *vertices, size_t count, C3D_Tex *texture,
                 PPPicaMaterial material, PPPicaBlend blend,
                 PPPicaDepth depth, int depth_write) {
    if (!vertices || !count || count % 3 || count > 65535 ||
        (unsigned)material > PP_PICA_MODULATE || (unsigned)blend > PP_PICA_ADDITIVE ||
        (unsigned)depth > PP_PICA_DEPTH_GREATER || (depth_write != 0 && depth_write != 1) ||
        (material != PP_PICA_COLOR && !texture)) return 0;
    C3D_AttrInfo *attrs = C3D_GetAttrInfo();
    AttrInfo_Init(attrs);
    if (AttrInfo_AddLoader(attrs, 0, GPU_FLOAT, 3) < 0 ||
        AttrInfo_AddLoader(attrs, 1, GPU_FLOAT, 2) < 0 ||
        AttrInfo_AddLoader(attrs, 2, GPU_FLOAT, 4) < 0) return 0;
    C3D_BufInfo *buf = C3D_GetBufInfo();
    BufInfo_Init(buf);
    if (BufInfo_Add(buf, vertices, sizeof(PPVertex), 3, 0x210) < 0) return 0;
    if (R_FAILED(GSPGPU_FlushDataCache((void *)vertices, (u32)(count * sizeof(PPVertex))))) return 0;
    if (material != PP_PICA_COLOR) C3D_TexBind(0, texture);
    for (int i=0; i<6; ++i) {
        C3D_TexEnv *env = C3D_GetTexEnv(i);
        C3D_TexEnvInit(env);
        if (i == 0) {
            C3D_TexEnvSrc(env, C3D_Both,
                material == PP_PICA_COLOR ? GPU_PRIMARY_COLOR : GPU_TEXTURE0,
                GPU_PRIMARY_COLOR, GPU_PRIMARY_COLOR);
            C3D_TexEnvFunc(env, C3D_Both, material == PP_PICA_MODULATE ? GPU_MODULATE : GPU_REPLACE);
        }
        C3D_DirtyTexEnv(env);
    }
    C3D_DepthTest(depth != PP_PICA_DEPTH_OFF,
                  depth == PP_PICA_DEPTH_LESS ? GPU_LESS : depth == PP_PICA_DEPTH_GREATER ? GPU_GREATER : GPU_ALWAYS,
                  depth_write ? GPU_WRITE_ALL : GPU_WRITE_COLOR);
    C3D_AlphaBlend(GPU_BLEND_ADD, GPU_BLEND_ADD,
                   blend == PP_PICA_OPAQUE ? GPU_ONE : GPU_SRC_ALPHA,
                   blend == PP_PICA_OPAQUE ? GPU_ZERO : blend == PP_PICA_ALPHA ? GPU_ONE_MINUS_SRC_ALPHA : GPU_ONE,
                   GPU_ONE, blend == PP_PICA_OPAQUE ? GPU_ZERO : GPU_ONE_MINUS_SRC_ALPHA);
    C3D_DrawArrays(GPU_TRIANGLES, 0, (int)count);
    return 1;
}

#include <stdlib.h>
#include <string.h>
int pp_pica_pool_init(PPPicaPool *p,size_t vertices,size_t ranges) {
    if(!p||vertices<3||vertices>65535||!ranges||ranges>vertices/3)return 0;
    memset(p,0,sizeof(*p));
    PPVertex *v=linearAlloc(vertices*sizeof(*v));
    PPBatchRange *r=calloc(ranges,sizeof(*r));
    if(!v||!r||!pp_batch_init(&p->batch,v,vertices,r,ranges)) {
        if(v)linearFree(v);
        free(r); return 0;
    }
    return 1;
}
void pp_pica_pool_close(PPPicaPool *p) {
    if(!p)return;
    if(p->batch.vertices)linearFree(p->batch.vertices);
    free(p->batch.ranges);memset(p,0,sizeof(*p));
}
int pp_pica_pool_draw(const PPPicaPool *p,const PPPicaDrawState *states,size_t count) {
    if(!p||!states)return 0;
    for(size_t i=0;i<p->batch.range_count;++i) {
        PPBatchRange r=p->batch.ranges[i];
        if(r.material>=count)return 0;
        const PPPicaDrawState *s=&states[r.material];
        if(!pp_pica_draw(p->batch.vertices+r.first,r.count,s->texture,s->material,
                         s->blend,s->depth,s->depth_write)) return 0;
    }
    return 1;
}
int pp_pica_upload_rgba8(C3D_Tex *t,const uint8_t *rgba,size_t bytes,unsigned w,unsigned h) {
    if(!t||!rgba||w<8||h<8||w>1024||h>1024||(w&(w-1))||(h&(h-1))||bytes!=(size_t)w*h*4)return 0;
    if(!C3D_TexInit(t,w,h,GPU_RGBA8))return 0;
    if(!pp_texture_rgba8(rgba,bytes,t->data,bytes,w,h)) { C3D_TexDelete(t);return 0; }
    C3D_TexFlush(t);
    C3D_TexSetFilter(t,GPU_LINEAR,GPU_LINEAR);
    C3D_TexSetWrap(t,GPU_CLAMP_TO_EDGE,GPU_CLAMP_TO_EDGE);
    return 1;
}
