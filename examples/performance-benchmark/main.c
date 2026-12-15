#include <stdint.h>
#include <stdio.h>
#include "pp_perf.h"
#include "pp_visibility.h"
#ifdef __3DS__
#include "pp_telemetry.h"
#endif
#ifdef __3DS__
#include <3ds.h>
#endif
int main(void) {
#ifdef __3DS__
    gfxInitDefault(); consoleInit(GFX_TOP,NULL);
#endif
    PPDrawRange draws[]={{1,0,3,1},{1,3,3,1},{1,6,3,0}};
    PPDrawRange merged[3];
    size_t n=0;
    int batch=pp_merge_draw_ranges(draws,3,merged,3,&n)==0 && n==2 && merged[0].count==6;
    PPStreamJob jobs[]={{1,30,0,0},{2,40,9,1},{3,20,1,0}};
    uint32_t ids[3];
    int stream=pp_plan_stream(jobs,3,65,ids,3,&n)==0 && n==2 && ids[0]==2 && ids[1]==3;
    PPPlane planes[6]={{1,0,0,1},{-1,0,0,1},{0,1,0,1},{0,-1,0,1},{0,0,1,1},{0,0,-1,1}};
    PPAabb inside={{0,0,0},{.5f,.5f,.5f}},outside={{2,0,0},{3,1,1}};
    int cull=pp_aabb_visible(&inside,planes)==1 && pp_aabb_visible(&outside,planes)==0;
    printf("PPA Performance checks\nDraw merging: %s\nPrefetch plan: %s\nAABB visibility: %s\n",batch?"PASS":"FAIL",stream?"PASS":"FAIL",cull?"PASS":"FAIL");
#ifdef __3DS__
    PPFrameSample storage[1]; PPTelemetry telemetry;
    uint64_t t0=pp_tick_now();
    svcSleepThread(1000000);
    PPFrameSample sample={pp_tick_now()-t0,0,0,0,0,0,0};
    int tickok=pp_telemetry_init(&telemetry,storage,1,pp_tick_frequency())==0 && pp_telemetry_push(&telemetry,&sample)==0;
    printf("Telemetry tick capture: %s\n",tickok?"PASS":"FAIL");
    batch=batch&&tickok;
    printf("START: exit\n");
    while(aptMainLoop()) {
        hidScanInput(); if(hidKeysDown()&KEY_START) break;
        gspWaitForVBlank(); gfxSwapBuffers();
    }
    gfxExit();
#endif
    return batch&&stream&&cull?0:1;
}
