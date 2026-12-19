#include "pp_telemetry.h"
#ifdef __3DS__
#include <3ds.h>
#endif
int pp_telemetry_init(PPTelemetry *t, PPFrameSample *storage, size_t n, uint64_t hz) {
    if (!t || !storage || !n || n>50000 || !hz) return -1;
    *t=(PPTelemetry){storage,n,0,0,0,hz};
    return 0;
}
int pp_telemetry_push(PPTelemetry *t, const PPFrameSample *s) {
    if (!t || !s || !t->samples || !t->capacity || !s->frame || (s->present&~31u)) return -1;
    t->samples[t->next]=*s;
    t->next=(t->next+1)%t->capacity;
    if (t->count<t->capacity) t->count++;
    else if (t->dropped!=UINT64_MAX) t->dropped++;
    return 0;
}
static int metric(FILE *out, uint64_t v, uint64_t hz, unsigned present) {
    if (fputc(',',out)==EOF) return -1;
    if (!present) return 0;
    return fprintf(out,"%.9f",1000.0*(double)v/(double)hz)<0?-1:0;
}
int pp_telemetry_csv(const PPTelemetry *t, FILE *out) {
    if (!t || !out || !t->samples || !t->capacity || !t->tick_hz || !t->count) return -1;
    if (fputs("frame_ms,cpu_ms,gpu_ms,wait_ms,stream_ms,logic_ms\n",out)==EOF) return -1;
    size_t start=(t->next+t->capacity-t->count)%t->capacity;
    for (size_t i=0;i<t->count;i++) {
        const PPFrameSample *s=&t->samples[(start+i)%t->capacity];
        if (fprintf(out,"%.9f",1000.0*(double)s->frame/(double)t->tick_hz)<0 ||
            metric(out,s->cpu,t->tick_hz,s->present&PP_T_CPU) ||
            metric(out,s->gpu,t->tick_hz,s->present&PP_T_GPU) ||
            metric(out,s->wait,t->tick_hz,s->present&PP_T_WAIT) ||
            metric(out,s->stream,t->tick_hz,s->present&PP_T_STREAM) ||
            metric(out,s->logic,t->tick_hz,s->present&PP_T_LOGIC) || fputc('\n',out)==EOF) return -1;
    }
    return ferror(out)?-1:0;
}
#ifdef __3DS__
uint64_t pp_tick_now(void) { return svcGetSystemTick(); }
uint64_t pp_tick_frequency(void) { return SYSCLOCK_ARM11; }
#endif

int pp_memory_ring_init(PPMemoryRing *r,PPMemoryFrame *storage,size_t n,uint64_t hz) {
    if(!r||!storage||!n||n>50000||!hz)return 0;
    *r=(PPMemoryRing){storage,n,0,0,0,hz};return 1;
}
int pp_memory_ring_push(PPMemoryRing *r,const PPMemoryFrame *s) {
    if(!r||!s||!r->samples||!r->capacity||!s->frame_ticks)return 0;
    r->samples[r->next]=*s;
    r->next=(r->next+1)%r->capacity;
    if(r->count<r->capacity)++r->count;
    else if(r->dropped<UINT64_MAX)++r->dropped;
    return 1;
}
int pp_memory_ring_csv(const PPMemoryRing *r,FILE *f) {
    if(!r||!f||!r->samples||!r->capacity||!r->count||!r->tick_hz)return 0;
    if(fputs("frame_ms,fcram_bytes,linear_bytes,vram_bytes,heap_peak_bytes,cache_bytes\n",f)==EOF)return 0;
    size_t start=(r->next+r->capacity-r->count)%r->capacity;
    for(size_t i=0;i<r->count;++i) {
        const PPMemoryFrame *s=&r->samples[(start+i)%r->capacity];
        if(fprintf(f,"%.9f,%lu,%lu,%lu,%lu,%lu\n",1000.0*s->frame_ticks/r->tick_hz,
                   (unsigned long)s->fcram,(unsigned long)s->linear,(unsigned long)s->vram,
                   (unsigned long)s->heap_peak,(unsigned long)s->cache)<0)return 0;
    }
    return !ferror(f);
}
