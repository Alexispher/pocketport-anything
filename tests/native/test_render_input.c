#include "pp_render_batch.h"
#include "pp_input.h"
#include <assert.h>
#include <string.h>
int main(void) {
    PPVertex src[3]={{1,2,3,0,0,1,1,1,1},{2,3,4,0,0,1,1,1,1},{3,4,5,0,0,1,1,1,1}};
    PPVertex out[12]; PPBatchRange ranges[3]; PPBatch b;
    assert(pp_batch_init(&b,out,12,ranges,3));
    assert(pp_batch_submit(&b,src,3,5)&&pp_batch_submit(&b,src,3,5));
    assert(pp_batch_submit(&b,src,3,2)&&pp_batch_submit(&b,src,3,5));
    assert(b.range_count==3 && b.vertex_count==12 && ranges[0].count==6 && ranges[2].first==9);
    assert(!pp_batch_submit(&b,src,3,1));assert(!memcmp(out,src,sizeof src));
    pp_batch_reset(&b);assert(!b.range_count && !b.vertex_count);
    uint8_t rgba[16*8*4], sw[sizeof rgba],seen[128]={0};
    for(unsigned i=0;i<128;++i) {rgba[4*i]=i;rgba[4*i+1]=2;rgba[4*i+2]=3;rgba[4*i+3]=4;}
    assert(pp_texture_rgba8(rgba,sizeof rgba,sw,sizeof sw,16,8));
    assert(sw[3]==0&&sw[7]==1&&sw[11]==16&&sw[4*64+3]==8);
    for(unsigned i=0;i<128;++i){assert(sw[i*4]==4&&sw[i*4+1]==3&&sw[i*4+2]==2);assert(!seen[sw[i*4+3]]++);}
    assert(!pp_texture_rgba8(rgba,sizeof rgba,sw,sizeof sw,12,8));
    PPCtrl state={0};state.held=PP_CTRL_A;state.axis[0]=-55;state.axis[4]=120;state.available_axes=17;
    PPCtrlBinding bindings[]={{PP_CTRL_A,-1,0},{0,0,-40},{0,2,40},{0,4,100},{PP_CTRL_B,-1,0}};
    uint32_t mask=0;assert(pp_ctrl_bind(&state,bindings,5,&mask)&&mask==11);
    bindings[4].axis=99;assert(!pp_ctrl_bind(&state,bindings,5,&mask)&&mask==11);
    return 0;
}
