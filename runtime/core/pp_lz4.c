#include "pp_lz4.h"
#include <string.h>
static int extend(const uint8_t *s,size_t n,size_t *i,size_t *v) {
    unsigned byte;
    do {
        if (*i>=n) return 0;
        byte=s[(*i)++];
        if (*v>SIZE_MAX-byte) return 0;
        *v+=byte;
    } while(byte==255);
    return 1;
}
int pp_lz4_decode(const uint8_t *s,size_t n,uint8_t *d,size_t cap) {
    if (!s || !d || !n) return 0;
    size_t i=0,o=0;
    while(i<n) {
        unsigned token=s[i++];
        size_t literal=token>>4, match=token&15;
        if(literal==15 && !extend(s,n,&i,&literal)) return 0;
        if(literal>n-i || literal>cap-o) return 0;
        memcpy(d+o,s+i,literal); i+=literal; o+=literal;
        if(i==n) return o==cap;
        if(n-i<2) return 0;
        unsigned offset=(unsigned)s[i]|((unsigned)s[i+1]<<8); i+=2;
        if(!offset || offset>o) return 0;
        if(match==15 && !extend(s,n,&i,&match)) return 0;
        if(match>SIZE_MAX-4 || match+4>cap-o) return 0;
        match+=4;
        while(match--) { d[o]=d[o-offset]; ++o; }
    }
    return 0;
}
