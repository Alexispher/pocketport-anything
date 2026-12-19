#ifndef PP_HUD_H
#define PP_HUD_H
#include <stdint.h>
/* Original fixed 5x7 diagnostic glyphs rendered as horizontal spans.
 * Uppercase/lowercase ASCII, digits, space, ':' '-' '.' '/' '?'. */
typedef void (*PPHudSpan)(void *context,int x,int y,int width,int height,uint32_t color);
int pp_hud_text(PPHudSpan span,void *ctx,const char *text,int x,int y,int scale,uint32_t color);
#endif
