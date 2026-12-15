#include "pp_psx_bus.h"
static int valid(uint32_t a, unsigned w) {
    return (w==1 || w==2 || w==4) && !(a & (w-1)) &&
           (a<0x20000000u || (a>=0x80000000u && a<0xc0000000u));
}
static uint8_t *memory(PPPsxBus *b, uint32_t a, unsigned w) {
    uint32_t p=a&0x1fffffffu;
    if (p<0x800000u && b->ram) return b->ram+(p&0x1fffffu);
    if (a<0xa0000000u && p>=0x1f800000u && p-0x1f800000u<=1024u-w && b->scratch)
        return b->scratch+(p-0x1f800000u);
    return NULL;
}
static int mmio(uint32_t p, unsigned w) { return p>=0x1f801000u && p-0x1f801000u<=0x1000u-w; }
int pp_psx_read(PPPsxBus *b,uint32_t a,unsigned w,uint32_t *v) {
    if (!b || !v || !valid(a,w)) return 0;
    uint8_t *p=memory(b,a,w); uint32_t value=0, phys=a&0x1fffffffu;
    if (p) { for(unsigned i=0;i<w;i++) value|=(uint32_t)p[i]<<(8*i); }
    else if (!mmio(phys,w) || !b->read_io || !b->read_io(b->context,phys,w,&value)) return 0;
    *v=w==4?value:value&((UINT32_C(1)<<(w*8))-1); return 1;
}
int pp_psx_write(PPPsxBus *b,uint32_t a,unsigned w,uint32_t v) {
    if (!b || !valid(a,w)) return 0;
    uint8_t *p=memory(b,a,w); uint32_t phys=a&0x1fffffffu;
    if (p) { for(unsigned i=0;i<w;i++) p[i]=(uint8_t)(v>>(8*i)); return 1; }
    if(w<4) v&=(UINT32_C(1)<<(w*8))-1;
    return mmio(phys,w) && b->write_io && b->write_io(b->context,phys,w,v);
}
