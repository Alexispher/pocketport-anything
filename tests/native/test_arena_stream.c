#include "pp_arena.h"
#include "pp_asset_stream.h"
#include <assert.h>
#include <string.h>
int main(int argc,char **argv) {
    uint8_t backing[4096], data[32*32], scratch[256];
    PPArena a; assert(pp_arena_init(&a,backing,sizeof backing,2048,PP_REGION_LINEAR));
    PPArenaMark mark=pp_arena_mark(&a);
    for(unsigned i=0;i<16;++i) {
        void *p=pp_arena_alloc(&a,16,64);
        assert(p&&!( (uintptr_t)p & 63));
    }
    assert(a.used<=2048&&a.peak==a.used);
    assert(!pp_arena_alloc(&a,2048,16));
    assert(pp_arena_rewind(&a,mark)&&a.used==0&&!pp_arena_rewind(&a,mark));
    PPSlotMeta meta[32];PPFixedPool pool;
    assert(pp_pool_init(&pool,data,sizeof data,meta,32,32));
    PPHandle handles[32];
    for(unsigned round=0;round<1000;++round) {
        for(unsigned i=0;i<32;++i) {
            uint8_t *p=pp_pool_acquire(&pool,&handles[i]);assert(p);
            memset(p,(int)i,32);
        }
        PPHandle h;assert(!pp_pool_acquire(&pool,&h));
        for(unsigned i=0;i<32;++i){uint8_t *p=pp_pool_get(&pool,handles[i]);assert(p&&p[0]==i);
            assert(pp_pool_release(&pool,handles[i])&&!pp_pool_get(&pool,handles[i])&&!pp_pool_release(&pool,handles[i]));}
    }
    assert(pool.peak==32&&pool.live==0);
    PPLODLevel l[]={{1,100,128},{2,200,64},{3,UINT64_MAX,16}};uint32_t id=0;
    assert(pp_lod_select(l,3,0,80,&id)&&id==2);
    assert(pp_lod_select(l,3,500,80,&id)&&id==3);
    assert(!pp_lod_select(l,3,0,15,&id));
    assert(argc==2);
    FILE *f=fopen(argv[1],"rb");assert(f);
    PPPack pack;assert(pp_pack_open(&pack,f));
    PPAssetStream source={&pack,scratch,sizeof scratch};
    PPSlot slots[2];PPCache cache;
    assert(pp_cache_init(&cache,slots,2,data,sizeof data,64));
    const void *v=NULL;size_t n;
    assert(pp_cache_acquire(&cache,1,pp_asset_stream_load,&source,&v,&n)&&n==64);
    for(unsigned i=0;i<64;++i)assert(((const uint8_t*)v)[i]=='A');
    assert(pp_cache_acquire(&cache,2,pp_asset_stream_load,&source,&v,&n)&&n==4&&!memcmp(v,"test",4));
    assert(!pp_cache_acquire(&cache,3,pp_asset_stream_load,&source,&v,&n));
    assert(pp_cache_release(&cache,1));
    assert(!pp_cache_acquire(&cache,3,pp_asset_stream_load,&source,&v,&n)); /* malformed */
    assert(pp_cache_release(&cache,2));
    assert(pp_cache_acquire(&cache,1,pp_asset_stream_load,&source,&v,&n)&&n==64);
    fclose(f);return 0;
}
