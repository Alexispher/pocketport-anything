#ifndef PP_JOBS_H
#define PP_JOBS_H
#include <stdint.h>
#include <stddef.h>
#define PP_JOB_CAPACITY 8u
typedef void (*PPJobFn)(void *);
typedef struct { PPJobFn fn; void *arg; uint64_t ticket; } PPJob;
typedef struct {
    PPJob slots[PP_JOB_CAPACITY];
    unsigned head,count;
    uint64_t issued,completed,active;
    int closed;
} PPJobs;
/* Zero-initialize. All operations require the same caller-owned lock.
 * A single consumer executes the returned job outside that lock. */
int pp_jobs_submit(PPJobs *q,PPJobFn fn,void *arg,uint64_t *ticket);
int pp_jobs_take(PPJobs *q,PPJob *job);
int pp_jobs_complete(PPJobs *q,uint64_t ticket);
#endif
