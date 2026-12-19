#include "pp_input_3ds.h"
#include <string.h>
static uint32_t keys(u32 val) {
    const struct {u32 k;uint32_t b;} map[]={
        {KEY_A,PP_CTRL_A},{KEY_B,PP_CTRL_B},{KEY_X,PP_CTRL_X},{KEY_Y,PP_CTRL_Y},
        {KEY_DUP,PP_CTRL_UP},{KEY_DDOWN,PP_CTRL_DOWN},{KEY_DLEFT,PP_CTRL_LEFT},{KEY_DRIGHT,PP_CTRL_RIGHT},
        {KEY_L,PP_CTRL_L},{KEY_R,PP_CTRL_R},{KEY_ZL,PP_CTRL_ZL},{KEY_ZR,PP_CTRL_ZR},
        {KEY_START,PP_CTRL_START},{KEY_SELECT,PP_CTRL_SELECT},{KEY_TOUCH,PP_CTRL_TOUCH}};
    uint32_t out=0;
    for(unsigned i=0;i<sizeof(map)/sizeof(map[0]);++i) if(val&map[i].k)out|=map[i].b;
    return out;
}
void pp_input_native_init(PPInput3DS *d) {
    if(!d)return;
    memset(d,0,sizeof(*d));
    d->gyro=R_SUCCEEDED(HIDUSER_EnableGyroscope());
    bool is_new=false;
    if(R_SUCCEEDED(APT_CheckNew3DS(&is_new))&&is_new)
        d->cstick=R_SUCCEEDED(irrstInit());
}
void pp_input_native_close(PPInput3DS *d) {
    if(!d)return;
    if(d->gyro) HIDUSER_DisableGyroscope();
    if(d->cstick) irrstExit();
    memset(d,0,sizeof(*d));
}
void pp_input_native_scan(const PPInput3DS *d,PPCtrl *s) {
    if(!d||!s)return;
    memset(s,0,sizeof(*s));
    hidScanInput();
    s->held=keys(hidKeysHeld());s->pressed=keys(hidKeysDown());s->released=keys(hidKeysUp());
    circlePosition p={0};
    hidCircleRead(&p);
    s->axis[0]=p.dx;s->axis[1]=p.dy;s->available_axes=3;
    if(d->cstick) { hidCstickRead(&p);s->axis[2]=p.dx;s->axis[3]=p.dy;s->available_axes|=12; }
    if(d->gyro) {
        angularRate a={0};hidGyroRead(&a);
        s->axis[4]=a.x;s->axis[5]=a.y;s->axis[6]=a.z;s->available_axes|=112;
    }
    if(s->held&PP_CTRL_TOUCH) {touchPosition t={0};hidTouchRead(&t);s->touch_x=t.px;s->touch_y=t.py;}
}
