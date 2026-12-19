/* Self-contained C99 support included in generated translation units.
 * All addresses are guest integers. RAM, state, and arguments must be disjoint. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <math.h>
#include <float.h>
#if FLT_RADIX != 2 || FLT_MANT_DIG != 24 || DBL_MANT_DIG != 53
#error Expected binary32 and binary64
#endif
enum { PP64_OK, PP64_BUDGET, PP64_PC, PP64_MEMORY, PP64_STATE, PP64_FLAGS, PP64_FP, PP64_SERVICE };
enum { PP64_V=1, PP64_C=2, PP64_Z=4, PP64_N=8, PP64_P=16, PP64_A=32 };
typedef struct {
    uint64_t r[32], pc;
    unsigned flags, valid;
    uint64_t fp[32], high[32];
} PP64State;

static inline uint64_t pp_mask(unsigned n) {
    return UINT64_MAX >> (64 - n);
}
static inline uint64_t pp_sx64(uint64_t v, unsigned n) {
    uint64_t bit = UINT64_C(1) << (n-1);
    return ((v & pp_mask(n)) ^ bit) - bit;
}
static inline uint64_t pp_asr(uint64_t v, unsigned k, unsigned n) {
    uint64_t mask=pp_mask(n);
    v &= mask;
    if (!k) return v;
    return (v >> k) | ((UINT64_C(0) - (v >> (n-1))) & (mask ^ (mask >> k)));
}
static inline uint64_t pp_ror(uint64_t v, unsigned k, unsigned n) {
    v &= pp_mask(n);
    return k ? ((v >> k) | (v << (n-k))) & pp_mask(n) : v;
}
static inline int pp_range(uint64_t address, uint64_t base, size_t len, unsigned bytes) {
    return address >= base && bytes <= len && address-base <= len-bytes;
}
static inline uint64_t pp_load64(const uint8_t *p, unsigned count) {
    uint64_t v=0;
    for (unsigned i=0; i<count; ++i) v |= (uint64_t)p[i] << (8*i);
    return v;
}
static inline void pp_store64(uint8_t *p, unsigned count, uint64_t v) {
    for (unsigned i=0; i<count; ++i) p[i]=(uint8_t)(v >> (8*i));
}
static inline unsigned pp_nzp(uint64_t result, unsigned n, int parity) {
    unsigned b=(unsigned)result & 255u;
    b ^= b >> 4;
    return (result ? 0u : PP64_Z) | ((result >> (n-1)) ? PP64_N : 0u)
        | ((parity && ((0x9669u >> (b & 15u)) & 1u)) ? PP64_P : 0u);
}
static inline void pp_arithmetic(PP64State *s, uint64_t x, uint64_t y,
        uint64_t v, unsigned n, int sub, int x86, int preserve_carry) {
    uint64_t sign=UINT64_C(1) << (n-1);
    unsigned carry=sub ? (x86 ? x < y : x >= y) : v < x;
    uint64_t overflow=(sub ? x^y : ~(x^y)) & (x^v) & sign;
    unsigned old=s->flags, valid=s->valid;
    s->flags=pp_nzp(v,n,x86) | (carry ? PP64_C : 0u) | (overflow ? PP64_V : 0u)
        | ((x86 && ((x^y^v) & 16)) ? PP64_A : 0u);
    s->valid=x86 ? 63u : 15u;
    if (preserve_carry) {
        s->flags=(s->flags & ~PP64_C) | (old & PP64_C);
        s->valid=(s->valid & ~PP64_C) | (valid & PP64_C);
    }
}
static inline void pp_imul_flags(PP64State *s, uint64_t x, uint64_t y, unsigned n) {
    uint64_t sign=UINT64_C(1) << (n-1), mask=pp_mask(n);
    uint64_t limit=((x ^ y) & sign) ? sign : sign-1;
    if (x & sign) x=(0-x) & mask;
    if (y & sign) y=(0-y) & mask;
    s->flags=(y && x > limit/y) ? PP64_C | PP64_V : 0;
    s->valid=PP64_C | PP64_V;
}
static inline void pp_shift_flags(PP64State *s, uint64_t x, uint64_t v,
                                  unsigned k, unsigned n, int left, int arithmetic) {
    if (!k) return;
    unsigned carry=(unsigned)(x >> (left ? n-k : k-1)) & 1;
    unsigned overflow=left ? ((unsigned)(v >> (n-1)) ^ carry)
                           : (arithmetic ? 0u : (unsigned)(x >> (n-1)));
    s->flags=pp_nzp(v,n,1) | (carry ? PP64_C : 0u) | (k==1 && overflow ? PP64_V : 0u);
    s->valid=PP64_N | PP64_Z | PP64_P | PP64_C | (k==1 ? PP64_V : 0u);
}

static inline uint64_t pp_div64(uint64_t x, uint64_t y, unsigned n, int is_signed) {
    uint64_t mask=pp_mask(n), sign=UINT64_C(1) << (n-1);
    if (!y) return 0;
    if (!is_signed) return x/y;
    int negative=!!((x^y)&sign);
    if (x&sign) x=(0-x)&mask;
    if (y&sign) y=(0-y)&mask;
    uint64_t q=x/y;
    return negative ? (0-q)&mask : q;
}
static inline void pp_carry_arithmetic(PP64State *s, uint64_t x, uint64_t y,
        uint64_t v, unsigned n, int sub, int x86, unsigned carry) {
    pp_arithmetic(s,x,y,v,n,sub,x86,0);
    unsigned c=sub ? (x<y || (carry && x==y))
                   : (v<x || (carry && v==x));
    if (sub && !x86) c=!c;
    s->flags=(s->flags & ~PP64_C) | (c ? PP64_C : 0);
}
