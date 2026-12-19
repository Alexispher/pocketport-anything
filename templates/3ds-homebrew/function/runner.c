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
    memcpy(memory, pp_image, PP_IMAGE_BYTES);
#if PP_MIPS32
    PPMipsState state={0};
    state.r[31]=UINT32_C(0xfffffffc);
    state.r[29]=(uint32_t)(PP_RAM_BASE+PP_RAM_BYTES-128u)&~7u;
    const unsigned count=PP_ARG_COUNT;
    for(unsigned i=0;i<count;++i) {
        if(i<4)state.r[4+i]=(uint32_t)pp_args[i];
        else put_ram(memory+(size_t)(state.r[29]-PP_RAM_BASE+i*4u),4,PP_GUEST_BIG,(uint32_t)pp_args[i]);
    }
    int rc=pp_mips_memory(&state,memory,sizeof memory,PP_RAM_BASE,PP_STEPS);
    uint64_t result=state.r[2],pc=state.pc;
#else
    PP64State state = {0};
    int rc = pp64_init(&state,memory,sizeof memory,PP_RAM_BASE,pp_args,PP_ARG_COUNT);
    if (!rc) rc = pp64_run(&state,memory,sizeof memory,PP_RAM_BASE,PP_STEPS);
    uint64_t result=state.r[0],pc=state.pc;
#endif
    printf("rc=%d pc=%" PRIx64 " result=%" PRIu64 "\n",rc,pc,result);
    if (rc) return rc;
    if (PP_HAS_EXPECTED && result!=PP_EXPECTED) return 6;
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
