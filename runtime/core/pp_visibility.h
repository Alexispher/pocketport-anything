#ifndef PP_VISIBILITY_H
#define PP_VISIBILITY_H
/* Inward-facing world-space planes: a*x+b*y+c*z+d >= 0 is inside.
 * Conservative world-space AABB test; touching is visible.
 * Returns 0 outside, 1 potentially visible, -1 invalid input.
 * Caller MUST treat invalid input as visible and never apply to collision/AI. */
typedef struct { float min[3], max[3]; } PPAabb;
typedef struct { float a,b,c,d; } PPPlane;
int pp_aabb_visible(const PPAabb *box, const PPPlane planes[6]);
#endif
