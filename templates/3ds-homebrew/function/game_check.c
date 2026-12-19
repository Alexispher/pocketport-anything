#include <stdio.h>
#include "pp_game.h"
int pp_score_check(void);
int pp_score_fault(void);
int main(void) {
    PPGame game;
    if (!pp_score_check()) return 1;
    pp_game_init(&game,2026);
    for (unsigned i=0; i<66; i++) pp_game_step(&game,i<4 ? PP_INPUT_LEFT : 0);
    if (pp_score_fault() || game.missed || game.score!=9) return 2;
    printf("Star Catcher: ticks=%u score=%u\n",(unsigned)game.ticks,(unsigned)game.score);
    return 0;
}
