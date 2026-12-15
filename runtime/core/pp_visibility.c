#include "pp_visibility.h"
#include <math.h>
#include <float.h>

int pp_aabb_visible(const PPAabb *box, const PPPlane planes[6]) {
    if (!box || !planes) return -1;
    for (int i=0;i<3;i++)
        if (!isfinite(box->min[i]) || !isfinite(box->max[i]) || box->min[i]>box->max[i]) return -1;
    /* Validate all planes before any early-out. */
    for (int i=0;i<6;i++) {
        const PPPlane *p=&planes[i];
        if (!isfinite(p->a)||!isfinite(p->b)||!isfinite(p->c)||!isfinite(p->d)||
            (p->a==0 && p->b==0 && p->c==0)) return -1;
    }
    for (int i=0;i<6;i++) {
        const PPPlane *p=&planes[i];
        double a=(double)p->a*(p->a>=0?box->max[0]:box->min[0]);
        double b=(double)p->b*(p->b>=0?box->max[1]:box->min[1]);
        double c=(double)p->c*(p->c>=0?box->max[2]:box->min[2]);
        double d=p->d;
        double margin=8.0*DBL_EPSILON*(fabs(a)+fabs(b)+fabs(c)+fabs(d));
        if (a+b+c+d < -margin) return 0;
    }
    return 1;
}
