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
static void scheduler_loop(void *arg) {
    PPScheduler *s=arg;
    for (;;) {
        PPJob job;
        LightLock_Lock(&s->lock);
        if(pp_jobs_take(&s->queue,&job)) {
            LightLock_Unlock(&s->lock);
            job.fn(job.arg);
            LightLock_Lock(&s->lock);
            pp_jobs_complete(&s->queue,job.ticket);
            LightEvent_Signal(&s->done);
            LightLock_Unlock(&s->lock);
        } else {
            int closed=s->queue.closed;
            LightEvent_Clear(&s->wake);
            LightLock_Unlock(&s->lock);
            if(closed) return;
            LightEvent_Wait(&s->wake);
        }
    }
}
int pp_scheduler_start(PPScheduler *s,size_t stack,int priority,unsigned percent) {
    if(!s||s->worker.thread||s->worker.restore_pending) return -1;
    s->queue=(PPJobs){0};
    LightLock_Init(&s->lock);
    LightEvent_Init(&s->wake,RESET_ONESHOT);
    LightEvent_Init(&s->done,RESET_ONESHOT);
    return pp_worker_start(&s->worker,scheduler_loop,s,stack,priority,percent);
}
int pp_scheduler_submit(PPScheduler *s,PPJobFn fn,void *arg,uint64_t *ticket) {
    if(!s||!s->worker.thread) return 0;
    LightLock_Lock(&s->lock);
    int ok=pp_jobs_submit(&s->queue,fn,arg,ticket);
    if(ok) LightEvent_Signal(&s->wake);
    LightLock_Unlock(&s->lock);
    return ok;
}
int pp_scheduler_wait(PPScheduler *s,uint64_t ticket,u64 timeout_ns) {
    if(!s||!s->worker.thread||!ticket) return -1;
    /* Wait in bounded slices; use a single absolute tick budget. */
    uint64_t start=svcGetSystemTick();
    for(;;) {
        LightLock_Lock(&s->lock);
        int valid=ticket<=s->queue.issued,done=ticket<=s->queue.completed;
        LightEvent_Clear(&s->done);
        LightLock_Unlock(&s->lock);
        if(!valid) return -1;
        if(done) return 0;
        uint64_t ticks=svcGetSystemTick()-start;
        double elapsed=(double)ticks*1e9/268123480.0;
        if(elapsed>=(double)timeout_ns) return 1;
        double remaining=(double)timeout_ns-elapsed;
        s64 slice=remaining>10000000.0?10000000:(s64)remaining;
        if(slice<=0) return 1;
        LightEvent_WaitTimeout(&s->done,slice);
    }
}
int pp_scheduler_close(PPScheduler *s,u64 timeout_ns) {
    if(!s) return -1;
    if(s->worker.thread) {
        LightLock_Lock(&s->lock);
        s->queue.closed=1;
        LightEvent_Signal(&s->wake);
        LightLock_Unlock(&s->lock);
    }
    return pp_worker_join(&s->worker,timeout_ns);
}
