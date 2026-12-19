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
