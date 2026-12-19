#include <stdint.h>
#include <stdio.h>
#ifdef __3DS__
#include <3ds.h>
#include <string.h>
#endif
void pp_block_arm32(uint64_t r[32]);
void pp_block_arm64(uint64_t r[32]);
void pp_block_x86(uint64_t r[32]);
void pp_block_x86_64(uint64_t r[32]);
void pp_ppc_block(uint32_t r[32]);
void pp_ppc64_block(uint64_t r[32]);
void pp_sm83_block(uint8_t r[9]);
void pp_thumb_block(uint32_t r[17]);
int pp_ppc64_memory(uint64_t r[32], uint8_t *ram, size_t size, uint64_t base);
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
    uint64_t p64[32]={0}; uint8_t gb[9]={0}, ram[4]={0}; uint32_t th[17]={0};
    pp_ppc64_block(p64); pp_sm83_block(gb); pp_thumb_block(th);
    int p64ok=p64[3]==UINT64_MAX;
    int memok=pp_ppc64_memory(p64,ram,4,0)==0 && p64[5]==UINT32_MAX;
    int gbok=gb[7]==0 && gb[8]==0xb0; int thok=th[0]==42 && th[16]==0;
    printf("PPC64: %s\nSM83: %s\nThumb: %s\nPPC64 RAM: %s\n",p64ok?"PASS":"FAIL",gbok?"PASS":"FAIL",thok?"PASS":"FAIL",memok?"PASS":"FAIL");
    printf("PocketPort Frontier\nARM32: %s\nARM64: %s\nx86: %s\nx86-64: %s\nPPC32: %s\n",
           aa?"PASS":"FAIL",bb?"PASS":"FAIL",cc?"PASS":"FAIL",dd?"PASS":"FAIL",pp?"PASS":"FAIL");
#ifdef __3DS__
    printf("START: exit\n");
    const char *marker=aa&&bb&&cc&&dd&&pp&&p64ok&&gbok&&thok&&memok?"PPA_FRONTIER_PASS":"PPA_FRONTIER_FAIL";
    while(aptMainLoop()) {
        svcOutputDebugString(marker,(int)strlen(marker));
        hidScanInput(); if(hidKeysDown()&KEY_START) break;
        gspWaitForVBlank(); gfxSwapBuffers();
    }
    gfxExit();
#endif
    return aa&&bb&&cc&&dd&&pp&&p64ok&&gbok&&thok&&memok?0:1;
}
