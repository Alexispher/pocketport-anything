#include "pp_jobs.h"
int pp_jobs_submit(PPJobs *q,PPJobFn fn,void *arg,uint64_t *ticket) {
    if(!q||!fn||!ticket||q->closed||q->count>=PP_JOB_CAPACITY||q->issued==UINT64_MAX) return 0;
    unsigned pos=(q->head+q->count)%PP_JOB_CAPACITY;
    *ticket=++q->issued;
    q->slots[pos]=(PPJob){fn,arg,*ticket};
    ++q->count;
    return 1;
}
int pp_jobs_take(PPJobs *q,PPJob *job) {
    if(!q||!job||!q->count||q->active) return 0;
    *job=q->slots[q->head];
    q->head=(q->head+1)%PP_JOB_CAPACITY;
    --q->count;
    q->active=job->ticket;
    return 1;
}
int pp_jobs_complete(PPJobs *q,uint64_t ticket) {
    if(!q||!ticket||q->active!=ticket||ticket!=q->completed+1) return 0;
    q->completed=ticket;
    q->active=0;
    return 1;
}
