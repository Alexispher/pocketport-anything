#include "pp_frame.h"
#include "pp_cache.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static int calls;
static int load(void *source, uint32_t id, void *dst, size_t cap, size_t *size) {
    (void)source; ++calls;
    if (id == 9 || cap < 4) return 0;
    memset(dst, (int)id, 4); *size = 4; return 1;
}
static void frame_test(void) {
    PPFrame f; unsigned count = 0;
    assert(!pp_frame_init(&f, 0, 4));
    assert(pp_frame_init(&f, 60, 4));
    for (unsigned i=0;i<1000;++i) { assert(pp_frame_begin(&f,1000)); while(pp_frame_take(&f)) ++count; }
    assert(count==60 && pp_frame_pending(&f)==0);
    assert(pp_frame_begin(&f,1000000));
    count=0; while(pp_frame_take(&f)) ++count;
    assert(count==4 && pp_frame_pending(&f)==56);
    assert(pp_frame_begin(&f,0)); count=0; while(pp_frame_take(&f)) ++count;
    assert(count==4 && pp_frame_pending(&f)==52);
    assert(!pp_frame_begin(&f,UINT64_MAX)); assert(pp_frame_pending(&f)==52);
    pp_frame_reset(&f); assert(!pp_frame_take(&f) && pp_frame_pending(&f)==0);
}
static void cache_test(void) {
    PPCache c; PPSlot slots[2]; unsigned char buf[16]; const void *a,*b,*p; size_t n;
    assert(!pp_cache_init(&c,slots,2,buf,15,8));
    assert(pp_cache_init(&c,slots,2,buf,sizeof buf,8));
    assert(pp_cache_acquire(&c,1,load,NULL,&a,&n) && n==4);
    assert(pp_cache_acquire(&c,1,load,NULL,&p,&n) && a==p && calls==1);
    assert(pp_cache_acquire(&c,2,load,NULL,&b,&n) && calls==2);
    assert(!pp_cache_acquire(&c,3,load,NULL,&p,&n) && !p && calls==2);
    assert(!pp_cache_reset(&c)); assert(pp_cache_release(&c,1));
    assert(!pp_cache_acquire(&c,3,load,NULL,&p,&n));
    assert(pp_cache_release(&c,1)); assert(pp_cache_acquire(&c,3,load,NULL,&p,&n));
    assert(p==a && *(const unsigned char*)b==2 && calls==3);
    assert(pp_cache_release(&c,2)); assert(pp_cache_release(&c,3));
    assert(!pp_cache_release(&c,3));
    assert(!pp_cache_acquire(&c,9,load,NULL,&p,&n) && !p);
    assert(pp_cache_acquire(&c,3,load,NULL,&p,&n) && calls==4);
    assert(pp_cache_release(&c,3)); assert(pp_cache_reset(&c));
    assert(pp_cache_acquire(&c,3,load,NULL,&p,&n) && calls==5);
    assert(pp_cache_release(&c,3));
}
int main(void) { frame_test(); puts("frame: PASS"); cache_test(); puts("cache: PASS"); return 0; }
