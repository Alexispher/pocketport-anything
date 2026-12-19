#ifndef PP_WORKER_H
#define PP_WORKER_H
#include <3ds.h>
/* One outstanding job, main-thread lifecycle, zero-initialize before use.
 * Core 1 opt-in only. No GPU calls from worker. Argument/output lifetime
 * extends until successful join. Caller controls suspend/exit and services.
 * Do not use alongside another owner of the APT CPU limit. */
typedef struct { Thread thread; u32 previous_limit; bool restore_pending; } PPWorker;
int pp_worker_start(PPWorker *w, ThreadFunc fn, void *arg, size_t stack, int priority, unsigned percent);
int pp_worker_join(PPWorker *w, u64 timeout_ns);
#include "pp_jobs.h"
/* Main-thread producer; callback may only access its owned buffers. A wait
 * failure does not cancel a job. Keep buffers alive until wait/close succeeds. */
typedef struct {
    PPWorker worker;
    PPJobs queue;
    LightLock lock;
    LightEvent wake,done;
} PPScheduler;
int pp_scheduler_start(PPScheduler *s,size_t stack,int priority,unsigned percent);
int pp_scheduler_submit(PPScheduler *s,PPJobFn fn,void *arg,uint64_t *ticket);
int pp_scheduler_wait(PPScheduler *s,uint64_t ticket,u64 timeout_ns);
int pp_scheduler_close(PPScheduler *s,u64 timeout_ns);
#endif
