#ifndef PP_FRAME_H
#define PP_FRAME_H
#include <stdint.h>
/* Single-threaded fixed tick accounting. Time supplied by monotonic caller.
 * Each successful take must correspond to one actual simulation update. */
typedef struct { uint64_t debt; uint32_t hz, limit, remaining; } PPFrame;
int pp_frame_init(PPFrame *f, uint32_t hz, uint32_t max_ticks);
int pp_frame_begin(PPFrame *f, uint64_t elapsed_us);
int pp_frame_take(PPFrame *f);
uint64_t pp_frame_pending(const PPFrame *f);
/* Call only for an intentional pause/clock discontinuity, not slow frames. */
void pp_frame_reset(PPFrame *f);
#endif
