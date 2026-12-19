/* The configured input image occupies the low end of guest memory. */
#include <stdio.h>
#include <inttypes.h>
#ifdef __3DS__
#include <3ds.h>
#endif
#include "translated.c"
#include "inputs.h"

static uint8_t memory[PP_RAM_BYTES];

static int execute(void) {
    PP64State state = {0};
    memcpy(memory, pp_image, PP_IMAGE_BYTES);
    int rc = pp64_init(&state,memory,sizeof memory,PP_RAM_BASE,pp_args,PP_ARG_COUNT);
    if (!rc) rc = pp64_run(&state,memory,sizeof memory,PP_RAM_BASE,PP_STEPS);
    printf("rc=%d pc=%" PRIx64 " result=%" PRIu64 "\n",rc,state.pc,state.r[0]);
    if (rc) return rc;
    if (PP_HAS_EXPECTED && state.r[0]!=PP_EXPECTED) return 6;
    return 0;
}
int main(void) {
#ifdef __3DS__
    gfxInitDefault();
    consoleInit(GFX_TOP,NULL);
#endif
    int rc=execute();
#ifdef __3DS__
    const char *marker=rc ? "PPA_FUNCTION_FAIL" : "PPA_FUNCTION_RETURNED";
    unsigned ticks=0;
    while (aptMainLoop()) {
        if (ticks++ % 30 == 0) svcOutputDebugString(marker,(int)strlen(marker));
        hidScanInput();
        if (hidKeysDown() & KEY_START) break;
        gspWaitForVBlank();
    }
    gfxExit();
#endif
    return rc;
}
