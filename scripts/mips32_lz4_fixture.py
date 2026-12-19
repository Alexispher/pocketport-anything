"""Generate MIPS32 code that sums three LZ4-decoded words in guest RAM."""
import struct
import sys
from pathlib import Path
from pocketport.mips_memory import lift_memory

# lw v0,0(a0); lw t0,4(a0); addu v0,v0,t0; lw t0,8(a0);
# jr ra; addu v0,v0,t0 (delay slot)
words=(0x8c820000,0x8c880004,0x00481021,0x8c880008,0x03e00008,0x00481021)
code=lift_memory(struct.pack(">6I",*words),"big",profile="mips32")
code+='''
#include "pp_lz4.h"
int pp_mips_lz4_fixture(void) {
    const uint8_t compressed[]={0xc0,0,0,0,7,0,0,0,14,0,0,0,21};
    uint8_t ram[12];
    PPMipsState s={0}; s.r[4]=0x8000; s.r[31]=UINT32_C(0xfffffffc);
    if(!pp_lz4_decode(compressed,sizeof compressed,ram,sizeof ram)) return 0;
    return pp_mips_memory(&s,ram,sizeof ram,0x8000,100)==0 && s.r[2]==42;
}
'''
if __name__=="__main__":
    Path(sys.argv[1]).write_text(code)
