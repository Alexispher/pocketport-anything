#ifndef PP_INPUT_3DS_H
#define PP_INPUT_3DS_H
#include <3ds.h>
#include "../core/pp_input.h"
typedef struct { bool gyro,cstick; } PPInput3DS;
/* Owns sensor enable/disable; call once after platform setup. */
void pp_input_native_init(PPInput3DS *d);
void pp_input_native_close(PPInput3DS *d);
void pp_input_native_scan(const PPInput3DS *d,PPCtrl *out);
#endif
