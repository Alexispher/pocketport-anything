#include "pp_psx_texture.h"
int pp_psx_sample(const uint16_t *vram,uint16_t page,uint16_t clut,uint32_t window,uint8_t u,uint8_t v,uint16_t *out) {
    unsigned depth=(page>>7)&3;
    if(!vram || !out || depth==3 || window>0xfffffu || (page&0x800u)) return 0;
    unsigned mx=(window&31)*8, my=((window>>5)&31)*8;
    unsigned x=(u&~mx)|(((window>>10)&31)*8&mx);
    unsigned y=(v&~my)|(((window>>15)&31)*8&my);
    unsigned bx=(page&15)*64, by=((page>>4)&1)*256;
    unsigned word=vram[((by+y)&511)*1024+((bx+(x>>(2-depth)))&1023)];
    if(depth<2) {
        unsigned bits=depth?8:4, idx=(word>>((x&((1u<<(2-depth))-1))*bits))&((1u<<bits)-1);
        word=vram[((clut>>6)&511)*1024+(((clut&63)*16+idx)&1023)];
    }
    *out=(uint16_t)word;return 1;
}
int pp_psx_pixel(uint16_t bg,uint16_t texel,uint8_t r,uint8_t g,uint8_t b,unsigned raw,unsigned semi,unsigned mode,unsigned check_mask,unsigned set_mask,uint16_t *out) {
    if(!out || !texel || raw>1 || semi>1 || mode>3 || check_mask>1 || set_mask>1 || (check_mask && (bg&0x8000))) return 0;
    uint8_t color[3]={r,g,b}; unsigned result=0;
    for(unsigned i=0;i<3;i++) {
        unsigned fg=(texel>>(5*i))&31, back=(bg>>(5*i))&31;
        if(!raw) { fg=(fg*color[i])>>7; if(fg>31) fg=31; }
        if(semi && (texel&0x8000)) {
            switch(mode) { case 0: fg=(back>>1)+(fg>>1);break; case 1:fg=back+fg;break; case 2:fg=back>fg?back-fg:0;break; default:fg=back+(fg>>2);break; }
            if(fg>31) fg=31;
        }
        result|=fg<<(5*i);
    }
    *out=(uint16_t)(result|(texel&0x8000)|(set_mask?0x8000:0)); return 1;
}
