#include "pp_telemetry.h"
#include <assert.h>
#include <string.h>
int main(void) {
    PPMemoryRing r;PPMemoryFrame store[2];
    assert(pp_memory_ring_init(&r,store,2,1000));
    for(unsigned i=1;i<10;++i) {
        PPMemoryFrame s={i,i*10,2,3,4,5};
        assert(pp_memory_ring_push(&r,&s));
    }
    assert(r.count==2&&r.dropped==7);
    FILE *f=tmpfile();assert(f);
    assert(pp_memory_ring_csv(&r,f));rewind(f);
    char b[256]={0};assert(fread(b,1,sizeof b-1,f)>0);
    assert(strstr(b,"8.000000000,80,2,3,4,5\n9.000000000,90,2,3,4,5\n"));
    fclose(f);return 0;
}
