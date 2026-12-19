/* Owned textured 3D geometry on top; independently rendered HUD below. */
#include <3ds.h>
#include <citro2d.h>
#include <stdio.h>
#include <string.h>
#include "pp_pica.h"
#include "pp_input_3ds.h"
#include "pp_hud.h"
extern const unsigned char pp_vshader[];
extern const uint32_t pp_vshader_size;
#define TRANSFER (GX_TRANSFER_FLIP_VERT(0)|GX_TRANSFER_OUT_TILED(0)|GX_TRANSFER_RAW_COPY(0)|GX_TRANSFER_IN_FORMAT(GX_TRANSFER_FMT_RGBA8)|GX_TRANSFER_OUT_FORMAT(GX_TRANSFER_FMT_RGB8)|GX_TRANSFER_SCALING(GX_TRANSFER_SCALE_NO))
static void quad(PPVertex *v,float x,float z,float color) {
    PPVertex corners[]={{x-.5f,-.5f,z,0,0,color,1,1,1},{x+.5f,-.5f,z,1,0,color,1,1,1},
                       {x+.5f,.5f,z,1,1,color,1,1,1},{x-.5f,.5f,z,0,1,color,1,1,1}};
    unsigned ids[]={0,1,2,0,2,3};
    for(unsigned i=0;i<6;++i)v[i]=corners[ids[i]];
}
static void hud_span(void *ctx,int x,int y,int w,int h,uint32_t color) {
    (void)ctx;
    C2D_DrawRectSolid((float)x,(float)y,0,(float)w,(float)h,color);
}
int main(void) {
    int rc=1,started=0,c2d=0,program=0,texok=0,poolok=0,inputok=0;
    C3D_RenderTarget *top=NULL,*bottom=NULL;
    DVLB_s *shader_data=NULL;
    shaderProgram_s shader;
    PPPicaPool pool={0};
    C3D_Tex texture;
    PPInput3DS input={0};
    gfxInitDefault();
    if(!C3D_Init(C3D_DEFAULT_CMDBUF_SIZE))goto done;
    started=1;
    if(!C2D_Init(C2D_DEFAULT_MAX_OBJECTS))goto done;
    c2d=1;C2D_Prepare();
    top=C3D_RenderTargetCreate(240,400,GPU_RB_RGBA8,GPU_RB_DEPTH24_STENCIL8);
    if(!top)goto done;
    C3D_RenderTargetSetOutput(top,GFX_TOP,GFX_LEFT,TRANSFER);
    bottom=C2D_CreateScreenTarget(GFX_BOTTOM,GFX_LEFT);
    if(!bottom)goto done;
    shader_data=DVLB_ParseFile((u32*)pp_vshader,pp_vshader_size);
    if(!shader_data)goto done;
    shaderProgramInit(&shader);program=1;
    if(shaderProgramSetVsh(&shader,&shader_data->DVLE[0])!=0)goto done;
    int uniform=shaderInstanceGetUniformLocation(shader.vertexShader,"projection");
    if(uniform<0)goto done;
    uint8_t rgba[8*8*4];
    for(unsigned y=0;y<8;++y)for(unsigned x=0;x<8;++x) {
        unsigned i=4*(8*y+x),c=((x/2)^(y/2))&1;
        rgba[i]=c?255:32;rgba[i+1]=c?100:220;rgba[i+2]=c?32:255;rgba[i+3]=255;
    }
    if(!pp_pica_upload_rgba8(&texture,rgba,sizeof rgba,8,8))goto done;
    texok=1;
    if(!pp_pica_pool_init(&pool,24,4))goto done;
    poolok=1;
    pp_input_native_init(&input);inputok=1;
    const PPPicaDrawState states[]={{&texture,PP_PICA_MODULATE,PP_PICA_OPAQUE,PP_PICA_DEPTH_GREATER,1}};
    C3D_Mtx projection;
    Mtx_PerspTilt(&projection,C3D_AngleFromDegrees(65),C3D_AspectRatioTop,1,100,false);
    float offset=0;
    unsigned frames=0;
    bool failed=false;
    while(aptMainLoop()) {
        PPCtrl snapshot;pp_input_native_scan(&input,&snapshot);
        if(snapshot.pressed&PP_CTRL_START)break;
        PPCtrlBinding bindings[]={{PP_CTRL_LEFT,PP_AXIS_CIRCLE_X,-40},{PP_CTRL_RIGHT,PP_AXIS_CIRCLE_X,40}};
        uint32_t active=0;
        if(!pp_ctrl_bind(&snapshot,bindings,2,&active)){failed=true;break;}
        if(active&1)offset-=.025f;
        if(active&2)offset+=.025f;
        if(offset>1)offset=1;
        if(offset< -1)offset=-1;
        if(!C3D_FrameBegin(C3D_FRAME_SYNCDRAW)){failed=true;break;}
        C3D_RenderTargetClear(top,C3D_CLEAR_ALL,0x182338ff,0);
        C3D_FrameDrawOn(top);
        C3D_BindProgram(&shader);
        C3D_CullFace(GPU_CULL_NONE);
        C3D_FVUnifMtx4x4(GPU_VERTEX_SHADER,uniform,&projection);
        pp_batch_reset(&pool.batch);
        PPVertex a[6],b[6];quad(a,-.65f+offset,-3,1);quad(b,.65f+offset,-3.8f,.7f);
        int ok=pp_batch_submit(&pool.batch,a,6,0)&&pp_batch_submit(&pool.batch,b,6,0)&&
               pool.batch.range_count==1&&pp_pica_pool_draw(&pool,states,1);
        C2D_Prepare();
        C2D_TargetClear(bottom,C2D_Color32(12,18,27,255));
        C2D_SceneBegin(bottom);
        char msg[180];
        snprintf(msg,sizeof msg,"PICA200 NATIVE SCENE\nVERTICES:%lu  BATCHES:%lu\nCIRCLE: %d / %d\nC-STICK: %d / %d\nGYRO: %d / %d / %d\nTOUCH: %u / %u",
              (unsigned long)pool.batch.vertex_count,(unsigned long)pool.batch.range_count,
              snapshot.axis[0],snapshot.axis[1],snapshot.axis[2],snapshot.axis[3],snapshot.axis[4],
              snapshot.axis[5],snapshot.axis[6],snapshot.touch_x,snapshot.touch_y);
        C2D_DrawRectSolid(12,12,0,296,3,C2D_Color32(35,192,224,255));
        pp_hud_text(hud_span,NULL,msg,14,24,2,C2D_Color32(230,240,255,255));
        if(snapshot.held&PP_CTRL_TOUCH)
            C2D_DrawRectSolid(snapshot.touch_x-2,snapshot.touch_y-2,0,5,5,C2D_Color32(255,192,45,255));
        C2D_Flush();C3D_FrameEnd(0);
        if(!ok){failed=true;break;}
        if(++frames%30==1) {
            const char *marker="PPA_GRAPHICS_SUBMITTED";
            svcOutputDebugString(marker,(int)strlen(marker));
        }
    }
    rc=failed||!frames;
done:
    if(inputok)pp_input_native_close(&input);
    if(started) C3D_FrameSync();
    if(poolok)pp_pica_pool_close(&pool);
    if(texok)C3D_TexDelete(&texture);
    if(program)shaderProgramFree(&shader);
    if(shader_data)DVLB_Free(shader_data);
    if(top)C3D_RenderTargetDelete(top);
    if(bottom)C3D_RenderTargetDelete(bottom);
    if(c2d)C2D_Fini();
    if(started)C3D_Fini();
    gfxExit();return rc;
}
