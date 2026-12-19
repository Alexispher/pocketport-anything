#include "pp_scene_gate.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    PPSceneGate g; uint64_t a,b;
    pp_scene_init(&g, 1);
    assert(pp_scene_begin(&g,2,7,&a)==1);
    assert(pp_scene_complete(&g,a,1,1)==1);
    assert(!pp_scene_commit(&g,a,1) && g.active==1);
    assert(pp_scene_begin(&g,3,7,&b)==1 && b>a);
    assert(!pp_scene_complete(&g,a,2,1));
    assert(pp_scene_complete(&g,b,3,1)==-1);
    assert(pp_scene_complete(&g,b,1,1)==1);
    assert(pp_scene_complete(&g,b,2,0)==1);
    assert(pp_scene_complete(&g,b,2,1)==1);
    assert(pp_scene_complete(&g,b,4,1)==1);
    assert(!pp_scene_ready(&g,b) && !pp_scene_commit(&g,b,1));
    assert(pp_scene_begin(&g,3,7,&a)==1);
    assert(pp_scene_complete(&g,a,1,1)==1);
    assert(pp_scene_complete(&g,a,2,1)==1);
    assert(pp_scene_complete(&g,a,4,1)==1 && pp_scene_ready(&g,a));
    assert(!pp_scene_commit(&g,a,0) && g.active==1);
    assert(pp_scene_commit(&g,a,1) && g.active==3);
    assert(!pp_scene_complete(&g,a,1,1));
    assert(pp_scene_begin(&g,4,1,&b)==1);
    assert(pp_scene_cancel(&g,b) && !pp_scene_complete(&g,b,1,1));
    assert(g.active==3);
    g.epoch=UINT64_MAX; assert(pp_scene_begin(&g,4,1,&b)==-1);
    puts("Scene gate: PASS");
}
