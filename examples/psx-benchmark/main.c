#include <stdint.h>
#include <stdio.h>
#ifdef __3DS__
#include <3ds.h>
#endif
int pp_psx_run(uint32_t *result);
int main(void) {
#ifdef __3DS__
    gfxInitDefault(); consoleInit(GFX_TOP,NULL);
#endif
    uint32_t result=0; int rc=pp_psx_run(&result);
    int ok=rc==0 && result==42;
    printf("PSX fixture: %s (rc=%d, result=%lu)\n",ok?"PASS":"FAIL",rc,(unsigned long)result);
#ifdef __3DS__
    while(aptMainLoop()) {
        hidScanInput(); if(hidKeysDown()&KEY_START) break;
        gspWaitForVBlank(); gfxSwapBuffers();
    }
    gfxExit();
#endif
    return ok?0:1;
}
