#include "pp_hud.h"
#include <assert.h>
#include <string.h>
static unsigned char screen[32][32];
static void draw(void *p,int x,int y,int w,int h,uint32_t c) {
    (void)p;
    assert(c==42 && x>=0 && y>=0 && x+w<=32 && y+h<=32);
    for(int row=y;row<y+h;++row)for(int col=x;col<x+w;++col)screen[row][col]=1;
}
int main(void) {
    assert(pp_hud_text(draw,NULL,"A\n2",0,0,1,42));
    assert(screen[0][1]&&screen[0][2]&&screen[0][3]&&!screen[0][0]&&!screen[0][4]);
    for(int c=0;c<5;++c)assert(screen[3][c]);
    assert(screen[9][1]&&screen[15][4]&&!screen[8][0]);
    char too_long[257];memset(too_long,'a',256);too_long[256]=0;
    assert(!pp_hud_text(draw,NULL,too_long,0,0,1,42));
    assert(!pp_hud_text(draw,NULL,"A",0,0,0,42));
    return 0;
}
