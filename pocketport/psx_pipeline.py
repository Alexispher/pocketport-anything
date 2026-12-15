"""Private PS-X EXE to bounded C99 workspace; no BIOS or commercial data included."""
from pathlib import Path
import struct
from .mips_memory import lift_memory

MAX_PAYLOAD = 65536


def prepare_psx(source: Path, output: Path, code_bytes: int) -> dict:
    source, output = Path(source), Path(output)
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 2048 + MAX_PAYLOAD:
        raise ValueError('Expected a regular PS-X EXE up to 64 KiB payload')
    with source.open('rb') as f:
        raw = f.read(2049 + MAX_PAYLOAD)
    if len(raw) < 2048 or len(raw) > 2048+MAX_PAYLOAD or raw[:8] != b'PS-X EXE':
        raise ValueError('Invalid PS-X EXE header')
    entry, gp, base, size = struct.unpack_from('<4I', raw, 16)
    _, data_size, _, bss_size, stack, stack_offset = struct.unpack_from('<6I', raw, 32)
    phys = base & 0x1fffffff
    if not size or size > len(raw)-2048 or base % 4 or not (base < 0x20000000 or 0x80000000 <= base < 0xc0000000) or phys+size > 0x200000:
        raise ValueError('Payload must fit in one 2 MiB PS1 RAM region')
    if data_size or bss_size or stack+stack_offset > 0xffffffff:
        raise ValueError('Separate data/BSS sections and stack overflow are unsupported')
    if type(code_bytes) is not int or not 0 < code_bytes <= 16384 or code_bytes % 4 or entry % 4 or not base <= entry <= base+size-code_bytes:
        raise ValueError('Explicit entry-relative code range must fit payload (1..4096 words)')
    payload = raw[2048:2048+size]
    code = payload[entry-base:entry-base+code_bytes]
    c = lift_memory(code, 'little', guest_base=entry)
    c += '\n#include <string.h>\nstatic uint8_t ram[PP_PSX_RAM_BYTES], scratch[PP_PSX_SCRATCH_BYTES];\n'
    c += 'static const uint8_t payload[] = {\n' + ',\n'.join(','.join(str(x) for x in payload[i:i+32]) for i in range(0,len(payload),32)) + '\n};\n'
    c += f'''int pp_psx_run(uint32_t *result) {{
    PPMipsState s={{0}}; PPPsxBus bus={{ram,scratch,0,0,0}};
    memset(ram,0,sizeof ram); memset(scratch,0,sizeof scratch);
    memcpy(ram+{phys}u,payload,sizeof payload);
    s.r[28]={gp}u; s.r[29]={stack+stack_offset}u; s.r[31]=UINT32_C(4294967292);
    int rc=pp_mips_psx(&s,&bus,100000u);
    if(result) *result=s.r[2];
    return rc;
}}
'''
    with output.open('x', encoding='utf-8', newline='\n') as f:
        f.write(c)
    return {'status':'c99-generated','entry':entry,'code_bytes':code_bytes,'payload_bytes':size,'output':str(output),'scope':'explicit isolated code region; no BIOS, MMIO devices or full game support'}


def fixture(path: Path) -> int:
    """Owned PS-X EXE fixture: JAL, load in JR delay slot, JR jump table, RAM alias."""
    base=0x80010000
    def j(op,i): return op<<26 | ((base+4*i)>>2)&0x3ffffff
    def ins(op,rs,rt,imm): return op<<26 | rs<<21 | rt<<16 | (imm&65535)
    # Save host return, call function, use old r2 in first target instruction,
    # then dispatch via JR r8 to a second region. Return through saved r16.
    words=[0x03e08021, j(3,9), ins(9,0,2,7), ins(9,2,3,1),
           ins(15,0,8,0x8001), ins(13,8,8,13*4), 0x01000008, 0,
           0, ins(15,0,1,0xa001), ins(9,1,1,16*4), 0x03e00008, ins(35,1,2,0),
           0x00431021, 0x02000008, 0]
    payload=struct.pack('<17I',*words,34).ljust(2048,b'\0')
    header=bytearray(2048); header[:8]=b'PS-X EXE'; struct.pack_into('<4I',header,16,base,0,base,len(payload))
    with Path(path).open('xb') as f: f.write(header+payload)
    return len(words)*4
