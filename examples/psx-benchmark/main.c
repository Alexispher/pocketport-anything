#include <stdint.h>
#include <stdio.h>
#ifdef __3DS__
#include <3ds.h>
#include <string.h>
#endif
int pp_psx_run(uint32_t *result);
#ifdef PP_MIPS_LZ4
int pp_mips_lz4_fixture(void);
#endif
int main(void) {
#ifdef __3DS__
    gfxInitDefault(); consoleInit(GFX_TOP,NULL);
#endif
    uint32_t result=0; int rc=pp_psx_run(&result);
    int ok=rc==0 && result==42;
#ifdef PP_MIPS_LZ4
    int lz4=pp_mips_lz4_fixture();
    printf("MIPS32 LZ4 fixture: %s\n",lz4?"PASS":"FAIL");
    ok=ok&&lz4;
#endif
    printf("PSX fixture: %s (rc=%d, result=%lu)\n",ok?"PASS":"FAIL",rc,(unsigned long)result);
#ifdef __3DS__
    const char *marker=ok?"PPA_PSX_MIPS_LZ4_PASS":"PPA_PSX_MIPS_LZ4_FAIL";
    while(aptMainLoop()) {
        svcOutputDebugString(marker,(int)strlen(marker));
        hidScanInput(); if(hidKeysDown()&KEY_START) break;
        gspWaitForVBlank(); gfxSwapBuffers();
    }
    gfxExit();
#endif
    return ok?0:1;
}
