#include "pp_frame.h"
#define UNIT 1000000u
int pp_frame_init(PPFrame *f, uint32_t hz, uint32_t max_ticks) {
    if (!f || !hz || hz > 1000 || !max_ticks || max_ticks > 1000) return 0;
    *f = (PPFrame){0, hz, max_ticks, 0};
    return 1;
}
int pp_frame_begin(PPFrame *f, uint64_t elapsed_us) {
    if (!f || !f->hz || elapsed_us > (UINT64_MAX - f->debt) / f->hz) return 0;
    f->debt += elapsed_us * f->hz;
    f->remaining = f->limit;
    return 1;
}
int pp_frame_take(PPFrame *f) {
    if (!f || !f->remaining || f->debt < UNIT) return 0;
    f->debt -= UNIT;
    --f->remaining;
    return 1;
}
uint64_t pp_frame_pending(const PPFrame *f) { return f ? f->debt / UNIT : 0; }
void pp_frame_reset(PPFrame *f) { if (f) { f->debt = 0; f->remaining = 0; } }
