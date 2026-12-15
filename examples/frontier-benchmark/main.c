#include <stdint.h>
#include <stdio.h>
#ifdef __3DS__
#include <3ds.h>
#endif
void pp_block_arm32(uint64_t r[32]);
void pp_block_arm64(uint64_t r[32]);
void pp_block_x86(uint64_t r[32]);
void pp_block_x86_64(uint64_t r[32]);
void pp_ppc_block(uint32_t r[32]);
int main(void) {
#ifdef __3DS__
    gfxInitDefault(); consoleInit(GFX_TOP,NULL);
#endif
    uint64_t a[32]={0}, b[32]={0}, c[32]={0}, d[32]={0};
    uint32_t p[32]={0};
    pp_block_arm32(a); pp_block_arm64(b); pp_block_x86(c);
    pp_block_x86_64(d); pp_ppc_block(p);
    int aa=a[0]==40 && a[1]==42 && a[2]==32 && a[3]==42;
    int bb=b[0]==40 && b[1]==42 && b[2]==5 && b[3]==65536;
    int cc=c[0]==40 && c[1]==UINT32_C(4294967255);
    int dd=d[0]==40 && d[1]==UINT64_C(18446744073709551575);
    int pp=p[3]==40 && p[4]==42 && p[5]==298;
    printf("PocketPort Frontier\nARM32: %s\nARM64: %s\nx86: %s\nx86-64: %s\nPPC32: %s\n",
           aa?"PASS":"FAIL",bb?"PASS":"FAIL",cc?"PASS":"FAIL",dd?"PASS":"FAIL",pp?"PASS":"FAIL");
#ifdef __3DS__
    printf("START: exit\n");
    while(aptMainLoop()) {
        hidScanInput(); if(hidKeysDown()&KEY_START) break;
        gspWaitForVBlank(); gfxSwapBuffers();
    }
    gfxExit();
#endif
    return aa&&bb&&cc&&dd&&pp?0:1;
}
