#include <stdint.h>
#include <stdio.h>
#include "score.h"
int pp_score_check(void);
int pp_score_fault(void);
int main(void) {
    if (!pp_score_check()) return 1;
    uint32_t state=2026u,acc=0,reference=0;
    for (unsigned i=0;i<66;++i) {
        state=state*1664525u+1013904223u;
        uint32_t a=state,b=i*UINT32_C(0x9e3779b9);
        acc+=pp_score_bonus(a,b);
        reference+=(a+b)*3u;
    }
    if (pp_score_fault() || acc!=reference) return 2;
    printf("Guest C99 integration: 66 chained calls, result=%lu\n",(unsigned long)acc);
    return 0;
}
