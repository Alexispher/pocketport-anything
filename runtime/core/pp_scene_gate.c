#include "pp_scene_gate.h"
#include <stddef.h>
void pp_scene_init(PPSceneGate *g, uint32_t active) {
    if (g) *g = (PPSceneGate){0, 0, 0, active, 0, 0};
}
int pp_scene_begin(PPSceneGate *g, uint32_t target, uint64_t required, uint64_t *epoch) {
    if (!g || !epoch || !target || !required || g->epoch == UINT64_MAX) return -1;
    ++g->epoch; g->pending = target; g->required = required;
    g->ready = 0; g->failed = 0; *epoch = g->epoch;
    return 1;
}
int pp_scene_complete(PPSceneGate *g, uint64_t epoch, uint64_t group, int ok) {
    if (!g || !group || (group & (group - 1)) || (ok != 0 && ok != 1)) return -1;
    if (!g->pending || g->epoch != epoch) return 0;
    if (!(g->required & group)) return -1;
    if (!ok) { g->failed = 1; g->ready &= ~group; }
    else if (!g->failed) g->ready |= group;
    return 1;
}
int pp_scene_ready(const PPSceneGate *g, uint64_t epoch) {
    return g && g->pending && g->epoch == epoch && !g->failed &&
           g->required && g->ready == g->required;
}
int pp_scene_commit(PPSceneGate *g, uint64_t epoch, int consumers_idle) {
    if (consumers_idle != 1 || !pp_scene_ready(g, epoch)) return 0;
    g->active = g->pending; g->pending = 0; g->required = g->ready = 0; return 1;
}
int pp_scene_cancel(PPSceneGate *g, uint64_t epoch) {
    if (!g || !g->pending || g->epoch != epoch) return 0;
    g->pending = 0; g->required = g->ready = 0; g->failed = 0; return 1;
}
