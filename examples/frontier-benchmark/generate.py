"""Generate original test functions from real machine instruction encodings."""
from pathlib import Path
import struct
from pocketport.isa_blocks import emit_c
from pocketport.ppc_block import emit_c as ppc_emit
from pocketport.retro_blocks import emit_c as retro_emit
from pocketport.ppc_memory import emit_c as memory_emit

def fixtures():
    return {
        "arm32":struct.pack("<4I",0xe3a00028,0xe2801002,0xe221200a,0xe1a03001),
        "arm64":struct.pack("<4I",0xd2800500,0x91000801,0x528000a2,0xf2a00023),
        "x86":bytes.fromhex("b82800000089c1f7d1"),
        "x86-64":bytes.fromhex("48b828000000000000004889c148f7d1"),
        "ppc32":struct.pack(">3I",(14<<26)|(3<<21)|40,(14<<26)|(4<<21)|(3<<16)|2,
                             (24<<26)|(4<<21)|(5<<16)|0x100),
    }

def generate(path):
    text=[]
    for isa,data in fixtures().items():
        text.append(ppc_emit(data) if isa=="ppc32" else emit_c(data,isa))
    text.append(ppc_emit(struct.pack(">I",(14<<26)|(3<<21)|65535),64))
    text.append(retro_emit(bytes.fromhex("3effc601"),"sm83"))
    text.append(retro_emit(struct.pack("<2H",0x2028,0x3002),"thumb"))
    text.append(memory_emit(struct.pack(">2I",(36<<26)|(3<<21)|(4<<16),(32<<26)|(5<<21)|(4<<16)),64))
    Path(path).write_text("\n".join(text),encoding="utf-8")

if __name__=="__main__":
    import sys
    generate(sys.argv[1])
