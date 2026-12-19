#ifndef PP_INPUT_H
#define PP_INPUT_H
#include <stdint.h>
enum { PP_CTRL_A=1u, PP_CTRL_B=2u, PP_CTRL_X=4u, PP_CTRL_Y=8u,
       PP_CTRL_UP=16u, PP_CTRL_DOWN=32u, PP_CTRL_LEFT=64u, PP_CTRL_RIGHT=128u,
       PP_CTRL_L=256u, PP_CTRL_R=512u, PP_CTRL_ZL=1024u, PP_CTRL_ZR=2048u,
       PP_CTRL_START=4096u, PP_CTRL_SELECT=8192u, PP_CTRL_TOUCH=16384u };
enum { PP_AXIS_CIRCLE_X,PP_AXIS_CIRCLE_Y,PP_AXIS_CSTICK_X,PP_AXIS_CSTICK_Y,
       PP_AXIS_GYRO_X,PP_AXIS_GYRO_Y,PP_AXIS_GYRO_Z,PP_AXIS_COUNT };
typedef struct {
    uint32_t held,pressed,released;
    int16_t axis[PP_AXIS_COUNT];
    uint16_t touch_x,touch_y;
    uint32_t available_axes;
} PPCtrl;
typedef struct { uint32_t buttons; int axis; int threshold; } PPCtrlBinding;
/* axis=-1 means button only; nonzero signed threshold acts as axis direction.
 * Output bits indexed by binding index (max 32). Either button or axis activates. */
int pp_ctrl_bind(const PPCtrl *snapshot,const PPCtrlBinding *bindings,unsigned count,uint32_t *active);
#endif
