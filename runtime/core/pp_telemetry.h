#ifndef PP_TELEMETRY_H
#define PP_TELEMETRY_H
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
/* Single owner, caller storage, overwrite oldest; no allocation or I/O on push.
 * Ticks are wall-clock durations, not exclusive CPU utilization. */
enum { PP_T_CPU=1, PP_T_GPU=2, PP_T_WAIT=4, PP_T_STREAM=8, PP_T_LOGIC=16 };
typedef struct {
    uint64_t frame, cpu, gpu, wait, stream, logic;
    unsigned present;
} PPFrameSample;
typedef struct {
    PPFrameSample *samples;
    size_t capacity, count, next;
    uint64_t dropped, tick_hz;
} PPTelemetry;
int pp_telemetry_init(PPTelemetry *t, PPFrameSample *storage, size_t count, uint64_t hz);
int pp_telemetry_push(PPTelemetry *t, const PPFrameSample *sample);
int pp_telemetry_csv(const PPTelemetry *t, FILE *out);
/* Per-frame owned resource accounting, independent of legacy timing ABI.
 * Values are bytes reserved by the instrumented engine, not total system RAM. */
typedef struct { uint64_t frame_ticks;uint32_t fcram,linear,vram,heap_peak,cache; } PPMemoryFrame;
typedef struct {
    PPMemoryFrame *samples; size_t capacity,count,next; uint64_t dropped,tick_hz;
} PPMemoryRing;
int pp_memory_ring_init(PPMemoryRing *r,PPMemoryFrame *storage,size_t n,uint64_t hz);
int pp_memory_ring_push(PPMemoryRing *r,const PPMemoryFrame *sample);
int pp_memory_ring_csv(const PPMemoryRing *r,FILE *out);
#ifdef __3DS__
uint64_t pp_tick_now(void);
uint64_t pp_tick_frequency(void);
#endif
#endif
