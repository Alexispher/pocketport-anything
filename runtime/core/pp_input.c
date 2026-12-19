#include "pp_input.h"
int pp_ctrl_bind(const PPCtrl *s,const PPCtrlBinding *b,unsigned n,uint32_t *active) {
    if(!s||!active||(!b&&n)||n>32) return 0;
    uint32_t result=0;
    for(unsigned i=0;i<n;++i) {
        int a=b[i].axis,t=b[i].threshold;
        if(a< -1||a>=PP_AXIS_COUNT||(a>=0&&(!t||t<-32768||t>32767))||
           (b[i].buttons&~32767u)) return 0;
        if((s->held&b[i].buttons)||(a>=0&&(s->available_axes&(1u<<a))&&
            (t>0?s->axis[a]>=t:s->axis[a]<=t))) result|=UINT32_C(1)<<i;
    }
    *active=result;
    return 1;
}
