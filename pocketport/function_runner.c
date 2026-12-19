/* The configured input image occupies the low end of guest memory. */
#include <stdio.h>
#include <inttypes.h>
#ifdef __3DS__
#include <3ds.h>
#endif
#include "translated.c"
#include "inputs.h"

static uint8_t memory[PP_RAM_BYTES];
#if PP_EXEC_SERVICES
#include <time.h>
typedef struct { size_t heap; uint32_t presents; } ServiceState;
static uint8_t video[320u*240u*3u];
static uint64_t service_ms(void) {
#ifdef __3DS__
    return osGetTime();
#else
    return (uint64_t)((double)clock()*1000.0/CLOCKS_PER_SEC);
#endif
}
static int guest_service(void *context,PP64State *s,uint8_t *ram,size_t len,uint64_t base,int arm) {
    ServiceState *v=context;
    uint64_t number=s->r[arm?8:0], a=s->r[arm?0:7], b=s->r[arm?1:6], c=s->r[arm?2:2];
    uint64_t result=UINT64_MAX;
    switch(number) {
        case 0: s->r[0]=a;return 2;
        case 1: {
            size_t heap=(v->heap+15u)&~(size_t)15u;
            if(a && heap<=len-65536u && a<=len-65536u-heap) {
                memset(ram+heap,0,(size_t)a);v->heap=heap+(size_t)a;result=base+heap;
            }
            break;
        }
        case 2: result=PP_SERVICE_ASSET_BYTES;break;
        case 3: /* read(offset, guest_destination, count) */
            if(a<=PP_SERVICE_ASSET_BYTES && c<=PP_SERVICE_ASSET_BYTES-a &&
               c<=UINT32_MAX && pp_range(b,base,len,(unsigned)c)) {
                memcpy(ram+(size_t)(b-base),pp_service_asset+(size_t)a,(size_t)c);result=c;
            }
            break;
        case 4: result=service_ms();break;
        case 5:
#ifdef __3DS__
            hidScanInput();result=hidKeysHeld();
#else
            result=0;
#endif
            break;
        case 6: { /* fill rectangle: (x|y<<16, w|h<<16, RGB888) */
            unsigned x=(unsigned)a&65535u,y=(unsigned)(a>>16)&65535u;
            unsigned w=(unsigned)b&65535u,h=(unsigned)(b>>16)&65535u;
            if(a>UINT32_MAX||b>UINT32_MAX||c>0xffffffu||x>=320u||y>=240u||w>320u-x||h>240u-y)break;
            for(unsigned i=y;i<y+h;++i)for(unsigned j=x;j<x+w;++j) {
                size_t pos=((size_t)i*320u+j)*3u;
                video[pos]=(uint8_t)(c>>16);video[pos+1]=(uint8_t)(c>>8);video[pos+2]=(uint8_t)c;
            }
            result=0;break;
        }
        case 7: {
#ifdef __3DS__
            u16 width,height;uint8_t *fb=gfxGetFramebuffer(GFX_BOTTOM,GFX_LEFT,&width,&height);
            if(!fb||width!=240||height!=320)break;
            for(unsigned y=0;y<240u;++y)for(unsigned x=0;x<320u;++x) {
                size_t src=((size_t)y*320u+x)*3u,dst=((size_t)x*240u+239u-y)*3u;
                fb[dst]=video[src+2];fb[dst+1]=video[src+1];fb[dst+2]=video[src];
            }
            gfxFlushBuffers();gfxSwapBuffers();gspWaitForVBlank();
#endif
            /* Return deterministic framebuffer hash on host and native. */
            uint32_t hash=2166136261u;
            for(size_t i=0;i<sizeof video;++i)hash=(hash^video[i])*16777619u;
            ++v->presents;result=hash;break;
        }
        default:return 0;
    }
    s->r[0]=result;return 1;
}
#endif

static int execute(void) {
    memcpy(memory, pp_image, PP_IMAGE_BYTES);
#if PP_MIPS32
    PPMipsState state={0};
    state.r[31]=UINT32_C(0xfffffffc);
    state.r[29]=(uint32_t)(PP_RAM_BASE+PP_RAM_BYTES-128u)&~7u;
    const unsigned count=PP_ARG_COUNT;
    for(unsigned i=0;i<count;++i) {
        if(i<4)state.r[4+i]=(uint32_t)pp_args[i];
        else put_ram(memory+(size_t)(state.r[29]-PP_RAM_BASE+i*4u),4,PP_GUEST_BIG,(uint32_t)pp_args[i]);
    }
    int rc=pp_mips_memory(&state,memory,sizeof memory,PP_RAM_BASE,PP_STEPS);
    uint64_t result=state.r[2],pc=state.pc;
#else
    PP64State state = {0};
    int rc = pp64_init(&state,memory,sizeof memory,PP_RAM_BASE,pp_args,PP_ARG_COUNT);
#if PP_EXEC_SERVICES
    ServiceState services={PP_IMAGE_BYTES,0};
    if(!rc) rc=pp64_run_services(&state,memory,sizeof memory,PP_RAM_BASE,PP_STEPS,guest_service,&services);
    printf("service_frames=%" PRIu32 "\n",services.presents);
#else
    if (!rc) rc = pp64_run(&state,memory,sizeof memory,PP_RAM_BASE,PP_STEPS);
#endif
    uint64_t result=state.r[0],pc=state.pc;
#endif
    printf("rc=%d pc=%" PRIx64 " result=%" PRIu64 "\n",rc,pc,result);
    if (rc) return rc;
    if (PP_HAS_EXPECTED && result!=PP_EXPECTED) return 6;
    return 0;
}
int main(void) {
#ifdef __3DS__
    gfxInitDefault();
    consoleInit(GFX_TOP,NULL);
#endif
    int rc=execute();
#ifdef __3DS__
    const char *marker=rc ? "PPA_FUNCTION_FAIL" : "PPA_FUNCTION_RETURNED";
    unsigned ticks=0;
    while (aptMainLoop()) {
        if (ticks++ % 30 == 0) svcOutputDebugString(marker,(int)strlen(marker));
        hidScanInput();
        if (hidKeysDown() & KEY_START) break;
        gspWaitForVBlank();
    }
    gfxExit();
#endif
    return rc;
}
