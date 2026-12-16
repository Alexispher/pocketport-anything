#include "pp_world.h"
#include <assert.h>
#include <stdint.h>
int main(void) {
    PPWorldChunk c[]={{1,40,0,0,1},{2,30,1,0,0},{3,20,2,0,1},{4,10,9,0,1}};
    uint32_t load[4],evict[4];size_t ln,en;
    assert(pp_world_plan(c,4,0,0,1,2,90,load,4,&ln,evict,4,&en)==0);
    assert(ln==1&&load[0]==2&&en==1&&evict[0]==4);
    assert(pp_world_plan(c,4,0,0,1,2,70,load,4,&ln,evict,4,&en)==0);
    assert(en==2&&evict[0]==3&&evict[1]==4);
    assert(pp_world_plan(c,4,0,0,1,2,69,load,4,&ln,evict,4,&en)==1&&ln==0&&en==0);
    assert(pp_world_plan(c,4,0,0,1,2,90,load,0,&ln,evict,4,&en)==-1&&ln==0&&en==0);
    c[3].id=1;
    assert(pp_world_plan(c,4,0,0,1,2,90,load,4,&ln,evict,4,&en)==-1);
    PPEntity a={3,9,0,0};
    assert(pp_entity_due(&a,0,0,1,2,1)==1);
    assert(pp_entity_due(&a,0,0,1,2,2)==0);
    a.critical=1;
    assert(pp_entity_due(&a,INT32_MIN,INT32_MAX,1,2,2)==1);
    a.critical=0;
    assert(pp_entity_due(&a,INT32_MIN,INT32_MAX,1,2,1)==1);
    assert(pp_entity_due(&a,0,0,2,1,1)==-1);
    return 0;
}
