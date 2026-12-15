#include "pp_draw.h"
#include <math.h>
int pp_draw_expand(const PPVertex *v, size_t nv, const uint16_t *indices,
                   size_t ni, PPVertex *out, size_t cap) {
    size_t i;
    if (!v || !indices || !out || !nv || nv > 65536u || !ni || ni % 3 ||
        ni > cap || ni > SIZE_MAX / sizeof(*out)) return 0;
    for (i=0; i<ni; ++i) {
        if (indices[i] >= nv) return 0;
        const PPVertex *p = &v[indices[i]];
        if (!isfinite(p->x) || !isfinite(p->y) || !isfinite(p->z) ||
            !isfinite(p->u) || !isfinite(p->v) || !isfinite(p->r) ||
            !isfinite(p->g) || !isfinite(p->b) || !isfinite(p->a) ||
            p->r < 0 || p->r > 1 || p->g < 0 || p->g > 1 ||
            p->b < 0 || p->b > 1 || p->a < 0 || p->a > 1) return 0;
    }
    for (i=0; i<ni; ++i) out[i] = v[indices[i]];
    return 1;
}
