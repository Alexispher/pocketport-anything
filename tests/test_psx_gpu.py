import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class GPUDecodeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc') and os.name!='nt','POSIX host C compiler required')
    def test_gp0_packets(self):
        core=Path(__file__).resolve().parents[1]/'runtime'/'core'
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); c=p/'test.c'; exe=p/'test'
            c.write_text('''#include "pp_psx_gpu.h"
#include <assert.h>
int main(void) {
    PPPsxPolygon p={0};
    uint32_t flat[]={0x20ff0000,0x00010002,0x000407ff,0x04000005};
    assert(pp_psx_polygon(flat,4,3,-2,&p));
    assert(p.count==3 && !p.textured && p.vertices[0].b==1);
    assert(p.vertices[0].x==5 && p.vertices[0].y==-1);
    assert(p.vertices[1].x==2 && p.vertices[2].y==-1026);
    uint32_t quad[]={0x3e0000ff,0,0x12340201,0x0000ff00,1,0x00400403,
      0x00ff0000,2,0x00000605,0x00ffffff,3,0x00000807};
    assert(pp_psx_polygon(quad,12,0,0,&p));
    assert(p.count==6 && p.textured && p.gouraud && p.semi && !p.raw_texture);
    assert(p.clut==0x1234 && p.page==0x0040);
    assert(p.vertices[0].r==1 && p.vertices[1].g==1 && p.vertices[2].b==1);
    assert(p.vertices[3].x==1 && p.vertices[4].x==2 && p.vertices[5].x==3 && p.vertices[5].u==7 && p.vertices[5].v==8);
    assert(!pp_psx_polygon(quad,11,0,0,&p) && p.count==6);
    assert(!pp_psx_polygon(quad,12,1024,0,&p) && p.count==6);
    uint32_t invalid=0xe1000000; assert(!pp_psx_polygon(&invalid,1,0,0,&p));
    uint8_t rgba[4]; unsigned stp;
    pp_psx_texel(0,rgba,&stp); assert(!rgba[3] && !stp);
    pp_psx_texel(0x8000,rgba,&stp); assert(rgba[3]==255 && stp && !rgba[0]);
    pp_psx_texel(0x7c1f,rgba,&stp); assert(rgba[0]==255 && !rgba[1] && rgba[2]==255 && !stp);
    return 0;
}''')
            subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-fsanitize=undefined','-I',str(core),str(c),str(core/'pp_psx_gpu.c'),'-o',str(exe)],check=True,timeout=30)
            subprocess.run([str(exe)],check=True,timeout=10)
