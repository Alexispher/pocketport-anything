#include "pp_hud.h"
#include <stddef.h>
/* Row bitmaps, most-significant visible bit at left. */
static const uint8_t digits[10][7]={
 {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},
 {30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,16,30,1,1,30},
 {14,16,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},
 {14,17,17,15,1,1,14}};
static const uint8_t letters[26][7]={
 {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},
 {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
 {14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
 {7,2,2,2,18,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
 {17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},
 {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
 {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
 {17,17,17,17,17,10,4},{17,17,17,21,21,27,17},{17,17,10,4,10,17,17},
 {17,17,10,4,4,4,4},{31,1,2,4,8,16,31}};
static const uint8_t colon[]={0,4,4,0,4,4,0},minus[]={0,0,0,31,0,0,0},
 dot[]={0,0,0,0,0,4,4},slash[]={1,2,2,4,8,8,16},question[]={14,17,1,2,4,0,4},
 space[]={0,0,0,0,0,0,0};
static const uint8_t *glyph(unsigned ch) {
    if(ch>='a'&&ch<='z')ch-='a'-'A';
    if(ch>='A'&&ch<='Z')return letters[ch-'A'];
    if(ch>='0'&&ch<='9')return digits[ch-'0'];
    switch(ch){case ' ':return space;case ':':return colon;case '-':return minus;
              case '.':return dot;case '/':return slash;default:return question;}
}
int pp_hud_text(PPHudSpan span,void *ctx,const char *text,int x,int y,int scale,uint32_t color) {
    if(!span||!text||scale<1||scale>8||x<-10000||x>10000||y<-10000||y>10000)return 0;
    int origin=x;
    /* bounded label prevents coordinate overflow and runaway command use */
    size_t n=0;while(n<256&&text[n])++n;
    if(n==256)return 0;
    for(size_t i=0;i<n;++i) {
        if(text[i]=='\n'){x=origin;y+=9*scale;continue;}
        const uint8_t *g=glyph((unsigned char)text[i]);
        for(unsigned row=0;row<7;++row) {
            unsigned col=0;
            while(col<5) {
                if(!(g[row]&(16u>>col))){++col;continue;}
                unsigned start=col++;
                while(col<5&&(g[row]&(16u>>col)))++col;
                span(ctx,x+(int)start*scale,y+(int)row*scale,(int)(col-start)*scale,scale,color);
            }
        }
        x+=6*scale;
    }
    return 1;
}
