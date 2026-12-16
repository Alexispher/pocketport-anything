#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "pp_perf.h"
#include "pp_visibility.h"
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
    const char *qa = batch&&stream&&cull ? "PPA_PERFORMANCE_PASS" : "PPA_PERFORMANCE_FAIL";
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
    return batch&&stream&&cull?0:1;
}
