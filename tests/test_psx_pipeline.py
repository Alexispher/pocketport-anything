from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from pocketport.psx_pipeline import fixture, prepare_psx


class PipelineTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'host C compiler required')
    def test_fixture_to_c_to_host(self):
        root=Path(__file__).resolve().parents[1]; core=root/'runtime'/'core'
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); raw=p/'sample.exe'; c=p/'generated.c'; exe=p/'benchmark'
            n=fixture(raw); self.assertEqual(n,64)
            prepare_psx(raw,c,n)
            with self.assertRaises(FileExistsError): prepare_psx(raw,c,n)
            subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-fsanitize=undefined','-I',str(core),str(c),str(core/'pp_psx_bus.c'),str(root/'examples'/'psx-benchmark'/'main.c'),'-o',str(exe)],check=True,timeout=30)
            r=subprocess.run([str(exe)],check=True,capture_output=True,text=True,timeout=10)
            self.assertIn('PASS (rc=0, result=42)',r.stdout)

    @unittest.skipUnless(shutil.which('cc'), 'host C compiler required')
    def test_bus_and_texture(self):
        root=Path(__file__).resolve().parents[1]; core=root/'runtime'/'core'
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); c=p/'test.c'; exe=p/'test'
            c.write_text('''#include "pp_psx_bus.h"
#include "pp_psx_texture.h"
#include <assert.h>
static uint8_t ram[PP_PSX_RAM_BYTES], scratch[1024];
static uint16_t vram[PP_PSX_VRAM_WORDS];
static int io(void *p,uint32_t a,unsigned w,uint32_t *v) { (void)p; if(a!=0x1f801810 || w!=4) return 0; *v=77; return 1; }
int main(void) {
    PPPsxBus b={ram,scratch,io,0,0}; uint32_t v=0; uint16_t c=0;
    assert(pp_psx_write(&b,0x80000004,4,0x12345678));
    assert(pp_psx_read(&b,0xa0200004,4,&v)&&v==0x12345678);
    assert(pp_psx_read(&b,5,1,&v)&&v==0x56);
    assert(!pp_psx_read(&b,5,2,&v)&&v==0x56);
    assert(pp_psx_write(&b,0x9f800000,1,42));
    assert(pp_psx_read(&b,0x1f800000,1,&v)&&v==42);
    assert(!pp_psx_read(&b,0xbf800000,1,&v));
    assert(pp_psx_read(&b,0xbf801810,4,&v)&&v==77);
    assert(!pp_psx_write(&b,0xbf801810,4,0));
    assert(!pp_psx_read(&b,0xc0000000,4,&v));
    vram[0]=0x4321;vram[1024+3]=0x801f;
    assert(pp_psx_sample(vram,0,64,0,2,0,&c)&&c==0x801f);
    vram[0]=0x0302;assert(pp_psx_sample(vram,128,64,0,1,0,&c)&&c==0x801f);
    assert(pp_psx_sample(vram,256,0,0,0,0,&c)&&c==0x0302);
    assert(!pp_psx_sample(vram,384,0,0,0,0,&c));
    assert(pp_psx_pixel(0,0x0010,128,128,128,0,0,0,0,0,&c)&&c==16);
    assert(pp_psx_pixel(0,0x0010,255,128,128,0,0,0,0,0,&c)&&c==31);
    assert(pp_psx_pixel(8,0x8010,128,128,128,1,1,0,0,0,&c)&&c==0x800c);
    assert(pp_psx_pixel(8,0x0010,128,128,128,1,1,0,0,0,&c)&&c==16);
    assert(!pp_psx_pixel(0,0,0,0,0,1,0,0,0,0,&c));
    assert(!pp_psx_pixel(0x8000,1,0,0,0,1,0,0,1,0,&c));
    return 0;
}''')
            subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-fsanitize=undefined','-I',str(core),str(c),str(core/'pp_psx_bus.c'),str(core/'pp_psx_texture.c'),'-o',str(exe)],check=True,timeout=30)
            subprocess.run([str(exe)],check=True,timeout=10)

    @unittest.skipUnless(shutil.which('cc'), 'host C compiler required')
    def test_jalr_and_invalid_dispatch(self):
        import struct
        from pocketport.mips_memory import lift_memory
        root=Path(__file__).resolve().parents[1]; core=root/'runtime'/'core'
        words=[(8<<21)|(10<<11)|9,0x24020005,0x03e00008,0, (10<<21)|8,0x24420001]
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); c=p/'dispatch.c'; exe=p/'dispatch'
            c.write_text(lift_memory(struct.pack('<6I',*words),'little',guest_base=0x80010000)+'''\n#include <assert.h>
int main(void) {
    PPPsxBus bus={0}; PPMipsState s={0}; s.r[8]=0x80010010; s.r[31]=0xfffffffc;
    assert(pp_mips_psx(&s,&bus,1)==1 && s.pc==1 && s.delay && s.r[10]==0x80010008);
    assert(pp_mips_psx(&s,&bus,1)==1 && s.pc==4 && s.r[2]==5);
    assert(pp_mips_psx(&s,&bus,10)==0 && s.r[2]==6);
    s=(PPMipsState){0}; s.r[8]=0x80010012;
    assert(pp_mips_psx(&s,&bus,10)==2 && s.r[2]==5);
    return 0;
}''')
            subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-fsanitize=undefined','-I',str(core),str(c),str(core/'pp_psx_bus.c'),'-o',str(exe)],check=True,timeout=30)
            subprocess.run([str(exe)],check=True,timeout=10)

    def test_invalid_input(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); raw=p/'fixture.exe'; out=p/'generated.c'
            fixture(raw)
            for n in (0,3,16388):
                with self.assertRaises(ValueError): prepare_psx(raw,out,n)
            raw.write_bytes(raw.read_bytes()[:2048])
            with self.assertRaises(ValueError): prepare_psx(raw,out,64)
            self.assertFalse(out.exists())
