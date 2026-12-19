#ifndef PP_SCENE_GATE_H
#define PP_SCENE_GATE_H
#include <stdint.h>
/* Allocation-free single-owner barrier. External synchronization is mandatory
 * when workers publish results. A bit represents an independently validated
 * resource group (not merely a completed read). No I/O or fence is performed. */
typedef struct {
    uint64_t epoch, required, ready;
    uint32_t active, pending;
    unsigned failed;
} PPSceneGate;
/* 0 means no active scene; target and required mask must be nonzero. */
void pp_scene_init(PPSceneGate *gate, uint32_t active);
int pp_scene_begin(PPSceneGate *gate, uint32_t target, uint64_t required, uint64_t *epoch);
/* 1 accepted, 0 stale/canceled, -1 invalid. A failed group stays failed until
 * a new epoch; late or duplicate successes cannot clear a failure. */
int pp_scene_complete(PPSceneGate *gate, uint64_t epoch, uint64_t group, int ok);
int pp_scene_ready(const PPSceneGate *gate, uint64_t epoch);
/* Commit only on the owner thread, after all required groups are valid and old
 * GPU/DSP/CPU consumers have actually drained. Keep old leases until then. */
int pp_scene_commit(PPSceneGate *gate, uint64_t epoch, int consumers_idle);
int pp_scene_cancel(PPSceneGate *gate, uint64_t epoch);
#endif
