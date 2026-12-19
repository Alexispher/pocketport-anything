/* Adapter for the original game's unsigned, two-argument scoring contract. */
#include "score.h"
#include "translated.c"

static int fault;
uint32_t pp_score_bonus(uint32_t catches, uint32_t difficulty) {
    PP64State state;
    const uint64_t args[2]={catches,difficulty};
    uint8_t stack[2048]={0};
    int rc=pp64_init(&state,stack,sizeof stack,0x8000,args,2);
    if (!rc) rc=pp64_run(&state,stack,sizeof stack,0x8000,4096);
    if (rc) {
        fault=rc;
        return 0;
    }
    return (uint32_t)state.r[0];
}
int pp_score_fault(void) { return fault; }
int pp_score_check(void) {
    static const uint32_t cases[][2]={{0,0},{1,2},{11,13},{UINT32_MAX,12},{0x80000001u,0x7ffffffeu}};
    for (unsigned i=0;i<sizeof cases/sizeof cases[0];i++) {
        uint32_t x=cases[i][0], y=cases[i][1];
        if (pp_score_bonus(x,y)!=(x+y)*3u || fault) return 0;
    }
    return 1;
}
