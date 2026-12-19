#include <errno.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
uint32_t pp_harness_eval(uint32_t a,uint32_t b);
static int number(const char *text,uint32_t *out) {
    char *end;
    if(!*text||*text=='-') return 0;
    errno=0;
    unsigned long long v=strtoull(text,&end,0);
    if(errno||*end||v>UINT32_MAX) return 0;
    *out=(uint32_t)v;return 1;
}
int main(int argc,char **argv) {
    uint32_t a,b;
    if(argc!=3||!number(argv[1],&a)||!number(argv[2],&b)) return 2;
    printf("result=%" PRIu32 "\n",pp_harness_eval(a,b));
    return 0;
}
