/* Deterministic translator output; do not hand-edit. */
#include "score.h"
uint32_t pp_score_bonus(uint32_t lhs, uint32_t rhs) {
    uint32_t raw = lhs + rhs;
    uint32_t multiplier = UINT32_C(3);
    uint32_t result = raw * multiplier;
    return result;
}
