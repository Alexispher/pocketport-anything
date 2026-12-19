#include <3ds.h>
#include <stdint.h>
#include <string.h>
#include "pp_display_3ds.h"
#include "pp_display_profile_generated.h"
uint32_t pp_harness_eval(uint32_t a,uint32_t b);
int main(void) {
    PPDisplay display;
    if(!pp_display_init(&display)) return 2;
    PPUIState ui;
    pp_ui_init(&ui,PP_PROFILE_ENABLED_PAGES,PP_PROFILE_INITIAL_PAGE);
    if(!pp_ui_set_bindings(&ui,(PPUIBindings){
        PP_PROFILE_BIND_PAUSE,PP_PROFILE_BIND_HELP,PP_PROFILE_BIND_BACK,
        PP_PROFILE_BIND_NEXT_PAGE,PP_PROFILE_BIND_PREVIOUS_PAGE,PP_PROFILE_BIND_CONFIRM})) {
        pp_display_shutdown(&display);return 3;
    }
    uint32_t value=pp_harness_eval(19,23);
    int ok=value==126u && pp_harness_eval(UINT32_MAX,1)==0;
    const char *marker=ok?"PPA_SOURCE_HARNESS_PASS":"PPA_SOURCE_HARNESS_FAIL";
    PPHUD hud={.title="RESULT",.primary_value=value,.secondary_value=(unsigned)ok,
               .secondary_max=1,.player_x=0,.item_x=1,.item_y=0,.grid_w=2,.grid_h=1};
    while(aptMainLoop()) {
        svcOutputDebugString(marker,(int)strlen(marker));
        hidScanInput();u32 down=hidKeysDown(),held=hidKeysHeld();
        if(down&KEY_START) break;
        touchPosition touch;circlePosition circle;
        hidTouchRead(&touch);hidCircleRead(&circle);
        PPUIInput input=pp_input_3ds(down,held,touch,circle);
        if(!PP_PROFILE_TOUCH_ENABLED)input.touch_active=0;
        PPUIResult result=pp_ui_step(&ui,&input);
        if(result.actions&PP_UI_ACTION_RESTART)pp_ui_message(&ui,"Integration checks repeated",60);
        if(result.simulation_allowed)++hud.ticks;
        pp_ui_tick(&ui);
        if(pp_display_begin(&display)) {
            pp_display_top(&display);
            C2D_DrawRectSolid(20,100,0,ok?360:40,20,ok?C2D_Color32(48,170,100,255):C2D_Color32(200,50,40,255));
            pp_display_bottom(&display,&ui,&hud);
            pp_display_end(&display);
        }
    }
    pp_display_shutdown(&display);return ok?0:1;
}
