#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "pp_perf.h"
#include "pp_world.h"
#include "pp_scene_gate.h"
#include "pp_visibility.h"
#ifdef __3DS__
#include <3ds.h>
#include "pp_telemetry.h"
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
    PPWorldChunk chunks[]={{1,40,0,0,1},{2,30,1,0,0},{3,20,2,0,1},{4,10,9,0,1}};
    uint32_t load[4],evict[4]; size_t ln,en;
    int world=pp_world_plan(chunks,4,0,0,1,2,90,load,4,&ln,evict,4,&en)==0 && ln==1 && load[0]==2 && en==1 && evict[0]==4;
    PPEntity actor={3,9,0,0};
    int ai=pp_entity_due(&actor,0,0,1,2,1)==1 && pp_entity_due(&actor,0,0,1,2,2)==0;
    PPSceneGate gate; uint64_t epoch;
    pp_scene_init(&gate,1);
    int scene = pp_scene_begin(&gate,2,3,&epoch)==1 &&
        pp_scene_complete(&gate,epoch,1,1)==1 && !pp_scene_commit(&gate,epoch,1) &&
        gate.active==1 && pp_scene_complete(&gate,epoch,2,1)==1 &&
        !pp_scene_commit(&gate,epoch,0) && pp_scene_commit(&gate,epoch,1) && gate.active==2;
    printf("Scene integrity gate: %s\n",scene?"PASS":"FAIL");
    printf("World residency: %s\nEntity scheduling: %s\n",world?"PASS":"FAIL",ai?"PASS":"FAIL");
    printf("PPA Performance checks\nDraw merging: %s\nPrefetch plan: %s\nAABB visibility: %s\n",batch?"PASS":"FAIL",stream?"PASS":"FAIL",cull?"PASS":"FAIL");
#ifdef __3DS__
    PPFrameSample storage[1]; PPTelemetry telemetry;
    uint64_t t0=pp_tick_now();
    svcSleepThread(1000000);
    PPFrameSample sample={pp_tick_now()-t0,0,0,0,0,0,0};
    int tickok=pp_telemetry_init(&telemetry,storage,1,pp_tick_frequency())==0 && pp_telemetry_push(&telemetry,&sample)==0;
    printf("Telemetry tick capture: %s\n",tickok?"PASS":"FAIL");
    batch=batch&&tickok;
    const char *qa = batch&&stream&&cull&&world&&ai&&scene ? "PPA_PERFORMANCE_PASS" : "PPA_PERFORMANCE_FAIL";
    svcOutputDebugString(qa, (int)strlen(qa));
    printf("START: exit\n");
    unsigned qa_frames = 0;
    while(aptMainLoop()) {
        if (++qa_frames >= 60) {
            svcOutputDebugString(qa, (int)strlen(qa));
            qa_frames = 0;
        }
        hidScanInput();
        u32 pressed = hidKeysDown();
        if (pressed & KEY_A) {
            const char *input = "PPA_INPUT_A_RECEIVED";
            svcOutputDebugString(input, (int)strlen(input));
        }
        if (pressed & KEY_START) break;
        gspWaitForVBlank(); gfxSwapBuffers();
    }
    gfxExit();
#endif
    return batch&&stream&&cull&&world&&ai&&scene?0:1;
}
