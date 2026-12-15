#include "pp_psx_gpu.h"
static int coord(uint32_t v) { v &= 2047; return v >= 1024 ? (int)v-2048 : (int)v; }
int pp_psx_polygon(const uint32_t *words, size_t n, int xoff, int yoff, PPPsxPolygon *out) {
    if (!words || !n || !out || xoff < -1024 || xoff > 1023 || yoff < -1024 || yoff > 1023) return 0;
    unsigned cmd=words[0]>>24;
    if ((cmd&0xe0)!=0x20) return 0;
    PPPsxPolygon p={0};
    p.textured=(cmd>>2)&1; p.gouraud=(cmd>>4)&1; p.semi=(cmd>>1)&1; p.raw_texture=cmd&1;
    unsigned nv=(cmd&8)?4:3;
    size_t expected=1+nv+(nv-1)*p.gouraud+nv*p.textured;
    if (n!=expected) return 0;
    PPVertex v[4]; size_t i=1; uint32_t color=words[0];
    for (unsigned j=0;j<nv;j++) {
        if (j && p.gouraud) color=words[i++];
        uint32_t xy=words[i++];
        v[j]=(PPVertex){.x=(float)(coord(xy)+xoff),.y=(float)(coord(xy>>16)+yoff),
            .r=(float)(color&255)/255.0f,.g=(float)((color>>8)&255)/255.0f,
            .b=(float)((color>>16)&255)/255.0f,.a=1.0f};
        if (p.textured) {
            uint32_t uv=words[i++]; v[j].u=(float)(uv&255); v[j].v=(float)((uv>>8)&255);
            if (j==0) p.clut=(uint16_t)(uv>>16);
            if (j==1) p.page=(uint16_t)(uv>>16);
        }
    }
    p.count=nv==3?3:6;
    p.vertices[0]=v[0]; p.vertices[1]=v[1]; p.vertices[2]=v[2];
    if (nv==4) { p.vertices[3]=v[1]; p.vertices[4]=v[2]; p.vertices[5]=v[3]; }
    *out=p; return 1;
}
void pp_psx_texel(uint16_t value, uint8_t rgba[4], unsigned *stp) {
    if (rgba) {
        for (unsigned i=0;i<3;i++) {
            unsigned v=(value>>(5*i))&31;
            rgba[i]=(uint8_t)((v<<3)|(v>>2));
        }
        rgba[3]=value?255:0;
    }
    if (stp) *stp=value>>15;
}
