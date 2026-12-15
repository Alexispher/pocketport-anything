#include "pp_perf.h"
#define PP_MAX_JOBS 1024u
int pp_merge_draw_ranges(const PPDrawRange *in, size_t n, PPDrawRange *out, size_t capacity, size_t *written) {
    if (!written) return -1;
    *written=0;
    if ((!in && n) || (!out && n) || capacity<n) return -1;
    for (size_t i=0;i<n;i++) {
        if (!in[i].count || in[i].count>UINT32_MAX-in[i].first || in[i].merge_safe>1u) return -1;
    }
    size_t k=0;
    for (size_t i=0;i<n;i++) {
        PPDrawRange cur=in[i];
        if (k && cur.merge_safe && out[k-1].merge_safe && cur.state==out[k-1].state &&
            out[k-1].first+out[k-1].count==cur.first && cur.count<=UINT32_MAX-out[k-1].count) {
            out[k-1].count+=cur.count;
        } else out[k++]=cur;
    }
    *written=k;
    return 0;
}
int pp_plan_stream(const PPStreamJob *jobs, size_t n, uint64_t budget, uint32_t *ids, size_t capacity, size_t *written) {
    if (!written) return -1;
    *written=0;
    if (n>PP_MAX_JOBS || capacity<n || (!jobs&&n) || (!ids&&n)) return -1;
    uint64_t required=0;
    unsigned char used[PP_MAX_JOBS]={0};
    for (size_t i=0;i<n;i++) {
        if (!jobs[i].bytes || jobs[i].required>1u) return -1;
        for (size_t j=0;j<i;j++) if (jobs[i].id==jobs[j].id) return -1;
        if (jobs[i].required) required+=jobs[i].bytes;
    }
    if (required>budget) return 1;
    size_t k=0;
    for (unsigned pass=0;pass<2;pass++) {
        for (;;) {
            size_t best=n;
            for (size_t i=0;i<n;i++) {
                if (used[i] || jobs[i].required!=(1u-pass) || jobs[i].bytes>budget) continue;
                if (best==n || jobs[i].priority<jobs[best].priority) best=i;
            }
            if (best==n) break;
            used[best]=1;
            ids[k++]=jobs[best].id;
            budget-=jobs[best].bytes;
        }
    }
    *written=k;
    return 0;
}
