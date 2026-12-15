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
#endif
