import pathlib
import shutil
import subprocess
import tempfile
import unittest


class JobsTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "C compiler required")
    def test_fifo_wrap_and_lifecycle(self):
        core = pathlib.Path(__file__).resolve().parents[1] / "runtime/core"
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp)
            (p/"test.c").write_text(r'''
#include "pp_jobs.h"
#include <assert.h>
static void add(void *p) { ++*(unsigned *)p; }
int main(void) {
    PPJobs q={0}; PPJob job; uint64_t ticket; unsigned n=0;
    for(unsigned batch=0;batch<1000;++batch) {
        for(unsigned i=0;i<PP_JOB_CAPACITY;i++) {
            assert(pp_jobs_submit(&q,add,&n,&ticket));
            assert(ticket==batch*PP_JOB_CAPACITY+i+1);
        }
        assert(!pp_jobs_submit(&q,add,&n,&ticket));
        for(unsigned i=0;i<PP_JOB_CAPACITY;i++) {
            assert(pp_jobs_take(&q,&job));
            assert(!pp_jobs_take(&q,&job));
            assert(!pp_jobs_complete(&q,job.ticket+1));
            job.fn(job.arg);
            assert(pp_jobs_complete(&q,job.ticket));
            assert(!pp_jobs_complete(&q,job.ticket));
        }
        assert(!pp_jobs_take(&q,&job));
    }
    assert(n==8000 && q.completed==8000);
    assert(pp_jobs_submit(&q,add,&n,&ticket));
    q.closed=1;
    assert(!pp_jobs_submit(&q,add,&n,&ticket));
    assert(pp_jobs_take(&q,&job));
    job.fn(job.arg);
    assert(pp_jobs_complete(&q,job.ticket)&&n==8001);
    return 0;
}
''')
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-fsanitize=undefined",
                            "-I",str(core),str(p/"test.c"),str(core/"pp_jobs.c"),"-o",str(p/"test")],check=True)
            subprocess.run([str(p/"test")],check=True)
