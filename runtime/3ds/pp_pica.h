#ifndef PP_PICA_H
#define PP_PICA_H
#include <citro3d.h>
#include "../core/pp_draw.h"
#include "../core/pp_render_batch.h"

/* Normalized material subset; caller must configure shader (v0 position,
 * v1 UV, v2 RGBA), render target, viewport, depth mapping, fragment mode,
 * lighting/fog and other out-of-scope state. No foreign GPU decoder. */
typedef enum { PP_PICA_COLOR, PP_PICA_TEXTURE, PP_PICA_MODULATE } PPPicaMaterial;
typedef enum { PP_PICA_OPAQUE, PP_PICA_ALPHA, PP_PICA_ADDITIVE } PPPicaBlend;
typedef enum { PP_PICA_DEPTH_OFF, PP_PICA_DEPTH_LESS, PP_PICA_DEPTH_GREATER } PPPicaDepth;
/* Must be called inside a valid C3D frame, using caller-owned linear memory.
 * Caller keeps vertices and texture alive until GPU completion. */
int pp_pica_draw(const PPVertex *vertices, size_t count, C3D_Tex *texture,
                 PPPicaMaterial material, PPPicaBlend blend,
                 PPPicaDepth depth, int depth_write);
/* Linear pool is owned by this object. Reset only after a successful
 * C3D_FrameBegin(C3D_FRAME_SYNCDRAW); close only after GPU completion. */
typedef struct { PPBatch batch; } PPPicaPool;
typedef struct {
    C3D_Tex *texture;
    PPPicaMaterial material;
    PPPicaBlend blend;
    PPPicaDepth depth;
    int depth_write;
} PPPicaDrawState;
int pp_pica_pool_init(PPPicaPool *p,size_t vertices,size_t ranges);
void pp_pica_pool_close(PPPicaPool *p);
int pp_pica_pool_draw(const PPPicaPool *p,const PPPicaDrawState *states,size_t count);
int pp_pica_upload_rgba8(C3D_Tex *texture,const uint8_t *rgba,size_t bytes,unsigned w,unsigned h);
#endif
