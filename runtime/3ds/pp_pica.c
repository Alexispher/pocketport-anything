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
