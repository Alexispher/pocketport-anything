#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "pp_perf.h"
#include "pp_world.h"
#include "pp_scene_gate.h"
#include "pp_visibility.h"
#ifdef __3DS__
#include <3ds.h>
#include "pp_telemetry.h"
#include "pp_worker.h"
#include "pp_arena.h"
typedef struct { uint32_t seed,result; } Work;
static void run_job(void *arg) {
    Work *w=arg;uint32_t v=w->seed;
    for(unsigned i=0;i<180000;++i){v^=v<<13;v^=v>>17;v^=v<<5;v+=i;}
    w->result=v;
}
/* Job buffers survive a timeout. Each measured pair uses identical seeds;
 * order alternates to reduce systematic warm-up and clock effects. */
#define CORE1_TRIALS 32u
static PPScheduler scheduler;
static Work paired_a,paired_b;
static PPFrameSample serial_samples[CORE1_TRIALS],paired_samples[CORE1_TRIALS];
static PPTelemetry serial_ring,paired_ring;
static uint64_t startup_ticks;
static int core1_ready;
static void core1_marker(const char *msg) {svcOutputDebugString(msg,(int)strlen(msg));}
static int serial_trial(Work *a,Work *b,uint64_t *elapsed) {
    uint64_t start=pp_tick_now();run_job(a);run_job(b);
    *elapsed=pp_tick_now()-start;return 1;
}
static int paired_trial(uint64_t *elapsed) {
    uint64_t start=pp_tick_now(),ticket;
    if(!pp_scheduler_submit(&scheduler,run_job,&paired_a,&ticket)) return 0;
    run_job(&paired_b);
    if(pp_scheduler_wait(&scheduler,ticket,UINT64_C(5000000000))) return 0;
    *elapsed=pp_tick_now()-start;return 1;
}
static void compare_core1(void) {
    core1_ready=0;
    if(scheduler.worker.thread||scheduler.worker.restore_pending) {
        if(pp_scheduler_close(&scheduler,0)!=0){core1_marker("PPA_CORE1_BUSY");return;}
    }
    uint64_t start=pp_tick_now();
    int rc=pp_scheduler_start(&scheduler,32768,0x30,30);
    startup_ticks=pp_tick_now()-start;
    if(rc) {
        pp_scheduler_close(&scheduler,UINT64_C(5000000000));
        core1_marker("PPA_CORE1_UNAVAILABLE");
        printf("Core 1 unavailable: %d\n",rc);return;
    }
    pp_telemetry_init(&serial_ring,serial_samples,CORE1_TRIALS,pp_tick_frequency());
    pp_telemetry_init(&paired_ring,paired_samples,CORE1_TRIALS,pp_tick_frequency());
    /* Warm the worker before taking measurements. */
    paired_a=(Work){1,0};paired_b=(Work){2,0};
    uint64_t ignored,serial_sum=0,paired_sum=0;
    int match=paired_trial(&ignored);
    for(unsigned i=0;i<CORE1_TRIALS&&match;++i) {
        Work a={17+i*19,0},b={33+i*23,0};paired_a=a;paired_b=b;
        uint64_t serial,parallel;
        if(i&1) match=paired_trial(&parallel)&&serial_trial(&a,&b,&serial);
        else match=serial_trial(&a,&b,&serial)&&paired_trial(&parallel);
        if(!match) break;
        match=a.result==paired_a.result&&b.result==paired_b.result;
        PPFrameSample sa={serial,0,0,0,0,serial,PP_T_LOGIC};
        PPFrameSample pa={parallel,0,0,0,0,parallel,PP_T_LOGIC};
        match=match&&pp_telemetry_push(&serial_ring,&sa)==0&&pp_telemetry_push(&paired_ring,&pa)==0;
        serial_sum+=serial;paired_sum+=parallel;
    }
    rc=pp_scheduler_close(&scheduler,UINT64_C(5000000000));
    if(rc) {core1_marker("PPA_CORE1_JOIN_FAILED");printf("Core 1 close: %d\n",rc);return;}
    core1_ready=match;
    core1_marker(match?"PPA_CORE1_MATCHED":"PPA_CORE1_MISMATCH");
    if(match) core1_marker("PPA_CORE1_PERSISTENT_MATCHED");
    printf("Core 1 %s (%u matched pairs)\n",match?"PASS":"FAIL",(unsigned)paired_ring.count);
    if(match) printf("Mean serial: %.3f ms\nMean persistent: %.3f ms\nStartup: %.3f ms\n",
        1000.0*serial_sum/pp_tick_frequency()/CORE1_TRIALS,
        1000.0*paired_sum/pp_tick_frequency()/CORE1_TRIALS,
        1000.0*startup_ticks/pp_tick_frequency());
}
static int export_core1(void) {
    if(!core1_ready) return 0;
    const char *paths[]={"sdmc:/ppa-core1-serial.csv","sdmc:/ppa-core1-persistent.csv"};
    PPTelemetry *rings[]={&serial_ring,&paired_ring};
    for(unsigned i=0;i<2;++i) {
        FILE *f=fopen(paths[i],"w");
        if(!f) return 0;
        int ok=pp_telemetry_csv(rings[i],f)==0;
        if(fclose(f)||!ok) return 0;
    }
    FILE *f=fopen("sdmc:/ppa-core1-run.txt","w");
    if(!f) return 0;
    bool new_model=false;
    int model_ok=R_SUCCEEDED(APT_CheckNew3DS(&new_model));
    int ok=fprintf(f,"benchmark=core1-persistent-v1\nmodel=%s\ntrials=%u\nrequested_cpu_percent=30\nstartup_ticks=%llu\ntick_hz=%llu\nmatched=1\n",
        model_ok?(new_model?"New3DS":"Old3DS"):"unknown",CORE1_TRIALS,(unsigned long long)startup_ticks,
        (unsigned long long)pp_tick_frequency())>0;
    return fclose(f)==0&&ok;
}

#endif
int main(void) {
#ifdef __3DS__
    gfxInitDefault(); consoleInit(GFX_TOP,NULL);
#endif
    PPDrawRange draws[]={{1,0,3,1},{1,3,3,1},{1,6,3,0}};
    PPDrawRange merged[3];
    size_t n=0;
    int batch=pp_merge_draw_ranges(draws,3,merged,3,&n)==0 && n==2 && merged[0].count==6;
    PPStreamJob jobs[]={{1,30,0,0},{2,40,9,1},{3,20,1,0}};
    uint32_t ids[3];
    int stream=pp_plan_stream(jobs,3,65,ids,3,&n)==0 && n==2 && ids[0]==2 && ids[1]==3;
    PPPlane planes[6]={{1,0,0,1},{-1,0,0,1},{0,1,0,1},{0,-1,0,1},{0,0,1,1},{0,0,-1,1}};
    PPAabb inside={{0,0,0},{.5f,.5f,.5f}},outside={{2,0,0},{3,1,1}};
    int cull=pp_aabb_visible(&inside,planes)==1 && pp_aabb_visible(&outside,planes)==0;
    PPWorldChunk chunks[]={{1,40,0,0,1},{2,30,1,0,0},{3,20,2,0,1},{4,10,9,0,1}};
    uint32_t load[4],evict[4]; size_t ln,en;
    int world=pp_world_plan(chunks,4,0,0,1,2,90,load,4,&ln,evict,4,&en)==0 && ln==1 && load[0]==2 && en==1 && evict[0]==4;
    PPEntity actor={3,9,0,0};
    int ai=pp_entity_due(&actor,0,0,1,2,1)==1 && pp_entity_due(&actor,0,0,1,2,2)==0;
    PPSceneGate gate; uint64_t epoch;
    pp_scene_init(&gate,1);
    int scene = pp_scene_begin(&gate,2,3,&epoch)==1 &&
        pp_scene_complete(&gate,epoch,1,1)==1 && !pp_scene_commit(&gate,epoch,1) &&
        gate.active==1 && pp_scene_complete(&gate,epoch,2,1)==1 &&
        !pp_scene_commit(&gate,epoch,0) && pp_scene_commit(&gate,epoch,1) && gate.active==2;
    printf("Scene integrity gate: %s\n",scene?"PASS":"FAIL");
    printf("World residency: %s\nEntity scheduling: %s\n",world?"PASS":"FAIL",ai?"PASS":"FAIL");
    printf("PPA Performance checks\nDraw merging: %s\nPrefetch plan: %s\nAABB visibility: %s\n",batch?"PASS":"FAIL",stream?"PASS":"FAIL",cull?"PASS":"FAIL");
#ifdef __3DS__
    static PPFrameSample storage[120]; PPTelemetry telemetry;
    static PPMemoryFrame memory_samples[120]; PPMemoryRing memory_ring;
    static uint8_t arena_storage[4096];
    PPArena arena;
    int arena_ok=pp_arena_init(&arena,arena_storage,sizeof arena_storage,sizeof arena_storage,PP_REGION_FCRAM) &&
                 pp_arena_alloc(&arena,512,16)!=NULL;
    int memory_ok=pp_memory_ring_init(&memory_ring,memory_samples,120,pp_tick_frequency());
    uint64_t t0=pp_tick_now();
    svcSleepThread(1000000);
    PPFrameSample sample={pp_tick_now()-t0,0,0,0,0,0,0};
    int tickok=pp_telemetry_init(&telemetry,storage,120,pp_tick_frequency())==0 && pp_telemetry_push(&telemetry,&sample)==0;
    printf("Telemetry tick capture: %s\n",tickok?"PASS":"FAIL");
    batch=batch&&tickok&&arena_ok&&memory_ok;
    const char *qa = batch&&stream&&cull&&world&&ai&&scene ? "PPA_PERFORMANCE_PASS" : "PPA_PERFORMANCE_FAIL";
    svcOutputDebugString(qa, (int)strlen(qa));
    printf("X: paired Core 1 workload | Y: export CSV\nSTART: exit\n");
    unsigned qa_frames = 0;
    uint64_t previous=pp_tick_now();
    while(aptMainLoop()) {
        if (++qa_frames >= 60) {
            svcOutputDebugString(qa, (int)strlen(qa));
            qa_frames = 0;
        }
        hidScanInput();
        u32 pressed = hidKeysDown();
        if (pressed & KEY_A) {
            const char *input = "PPA_INPUT_A_RECEIVED";
            svcOutputDebugString(input, (int)strlen(input));
        }
        if (pressed & KEY_X) compare_core1();
        if (pressed & KEY_Y) {
            FILE *f=fopen("sdmc:/ppa-performance.csv","w");
            int ok=f&&pp_telemetry_csv(&telemetry,f)==0;
            if(f&&fclose(f))ok=0;
            FILE *m=fopen("sdmc:/ppa-memory.csv","w");
            int mok=m&&pp_memory_ring_csv(&memory_ring,m);
            if(m&&fclose(m))mok=0;
            printf("CSV export: %s\n",ok&&mok?"PASS":"FAIL");
            if(core1_ready) printf("Core 1 paired CSVs: %s\n",export_core1()?"PASS":"FAIL");
        }
        if (pressed & KEY_START) break;
        gspWaitForVBlank(); gfxSwapBuffers();
        uint64_t now=pp_tick_now(),elapsed=now-previous;previous=now;
        PPFrameSample frame={elapsed,0,0,0,0,0,0};
        pp_telemetry_push(&telemetry,&frame);
        PPMemoryFrame mem={elapsed,arena_ok?(uint32_t)arena.used:0,0,0,arena_ok?(uint32_t)arena.peak:0,0};
        pp_memory_ring_push(&memory_ring,&mem);
    }
    if(scheduler.worker.thread||scheduler.worker.restore_pending)
        pp_scheduler_close(&scheduler,UINT64_C(5000000000));
    gfxExit();
#endif
    return batch&&stream&&cull&&world&&ai&&scene?0:1;
}
