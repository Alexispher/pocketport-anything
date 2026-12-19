#include "pp_worker.h"
static int restore(PPWorker *w) {
    if (!w->restore_pending) return 0;
    if (R_FAILED(APT_SetAppCpuTimeLimit(w->previous_limit))) return -3;
    w->restore_pending=false;
    return 0;
}
int pp_worker_start(PPWorker *w, ThreadFunc fn, void *arg, size_t stack, int priority, unsigned percent) {
    if (!w || !fn || w->thread || w->restore_pending || stack<4096 || stack>1048576 ||
        priority<0x18 || priority>0x3f || !percent || percent>30) return -1;
    if (R_FAILED(APT_GetAppCpuTimeLimit(&w->previous_limit))) return -2;
    if (R_FAILED(APT_SetAppCpuTimeLimit(percent))) return -2;
    w->restore_pending=true;
    w->thread=threadCreate(fn,arg,stack,priority,1,false);
    if (!w->thread) return restore(w)==0?-2:-3;
    return 0;
}
int pp_worker_join(PPWorker *w, u64 timeout_ns) {
    if (!w) return -1;
    if (w->thread) {
        if (R_FAILED(threadJoin(w->thread,timeout_ns))) return 1;
        threadFree(w->thread);
        w->thread=NULL;
    }
    return restore(w);
}
