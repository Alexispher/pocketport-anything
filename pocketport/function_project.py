"""Reproducible owned-function projects: explicit code, RAM image, ABI and budget."""
from __future__ import annotations
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from .function_ir import decode, read_code, MASK
from .function_c import emit
from .mips_memory import lift_memory

MAX_RAM=16*1024*1024
MAX_IMAGE=1024*1024
FILES=("translated.c","runner.c","inputs.h","graph.json","Makefile","smoke.json")
MAKEFILE='''ifeq ($(strip $(DEVKITARM)),)
$(error DEVKITARM is unset)
endif
ifeq ($(strip $(DEVKITPRO)),)
$(error DEVKITPRO is unset)
endif
CC := $(DEVKITARM)/bin/arm-none-eabi-gcc
ARCH := -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft
CFLAGS := $(ARCH) -D__3DS__ -std=c99 -O2 -Wall -Wextra -Werror -ffile-prefix-map=$(CURDIR)=. -I$(DEVKITPRO)/libctru/include
LDFLAGS := $(ARCH) -specs=3dsx.specs -L$(DEVKITPRO)/libctru/lib
.PHONY: all clean
all: function.3dsx
function.elf: runner.c translated.c inputs.h
	$(CC) $(CFLAGS) runner.c $(LDFLAGS) -lctru -lm -o $@
function.3dsx: function.elf
	$(DEVKITPRO)/tools/bin/3dsxtool $< $@
clean:
	rm -f function.elf function.3dsx
'''
SCHEMA="ppa-function-project-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Expected regular file: {path}")
    return digest(path.read_bytes())


def write_json(path,data):
    path.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n",encoding="utf-8")


def translation(source,isa,abi=None,base=0x1000,entry=None,endian="big"):
    raw=read_code(Path(source))
    if isa=="mips32":
        if abi not in (None,"o32") or entry not in (None,base):
            raise ValueError("MIPS32 requires o32 and entry at code base")
        c=lift_memory(raw,endian,guest_base=base,profile="mips32")
        graph={"isa":isa,"abi":"o32","entry":base,"endian":endian,"word_count":len(raw)//4}
    else:
        fn=decode(raw,isa,abi,base,entry)
        c,graph=emit(fn),fn.report()
    return c,graph,digest(raw)


def lift_file(source,out,isa,abi=None,base=0x1000,entry=None,endian="big"):
    c,graph,sha=translation(source,isa,abi,base,entry,endian)
    with Path(out).open("x",encoding="utf-8") as f:
        f.write(c)
    return {"status":"c99-generated","sha256":sha,"output":str(out),"graph":graph}


def create(source,out,*,isa,abi=None,base=0x1000,entry=None,endian="big",
           ram_base=0x8000,ram_bytes=65536,image=None,args=(),expected=None,steps=100000,
           _translation=None,_data=None,_services=False,_asset=b""):
    c,graph,sha=_translation or translation(source,isa,abi,base,entry,endian)
    mips=isa=="mips32"
    limit=0xffffffff if mips else MASK
    if not 1024<=ram_bytes<=MAX_RAM or not 0<=ram_base<=limit-ram_bytes or ram_base%16:
        raise ValueError("Invalid aligned RAM range or budget")
    if len(args)>(32 if not mips else 16) or any(type(a) is not int or not 0<=a<=limit for a in args):
        raise ValueError("Invalid argument vector")
    if expected is not None and not 0<=expected<=limit:
        raise ValueError("Invalid expected result")
    if not 1<=steps<=100000000:
        raise ValueError("Invalid execution budget")
    data=_data if _data is not None else b""
    if image:
        p=Path(image)
        if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX_IMAGE:
            raise ValueError("Invalid RAM image file")
        data=p.read_bytes()
    if len(data)>ram_bytes-512:
        raise ValueError("RAM image overlaps reserved stack space")
    p=Path(out).absolute()
    if p.exists() or p.is_symlink():
        raise FileExistsError(p)
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".ppa-function-",dir=p.parent) as tmp:
        d=Path(tmp)/"project";d.mkdir()
        (d/"translated.c").write_text(c,encoding="utf-8")
        shutil.copyfile(Path(__file__).with_name("function_runner.c"),d/"runner.c")
        (d/"Makefile").write_text(MAKEFILE)
        write_json(d/"graph.json",graph)
        array=",\n".join(",".join(str(v) for v in data[i:i+32]) for i in range(0,len(data),32)) or "0"
        values=",".join(f"UINT64_C({a})" for a in args) or "0"
        asset_array=",".join(str(x) for x in _asset) or "0"
        (d/"inputs.h").write_text(f'''#define PP_MIPS32 {int(mips)}
#define PP_EXEC_SERVICES {int(_services)}
#define PP_SERVICE_ASSET_BYTES {len(_asset)}u
#if PP_EXEC_SERVICES
static const uint8_t pp_service_asset[]={{{asset_array}}};
#endif
#define PP_GUEST_BIG {int(endian=="big")}
#define PP_RAM_BASE UINT64_C({ram_base})
#define PP_RAM_BYTES {ram_bytes}u
#define PP_STEPS {steps}u
#define PP_HAS_EXPECTED {int(expected is not None)}
#define PP_EXPECTED UINT64_C({expected or 0})
#define PP_IMAGE_BYTES {len(data)}u
#define PP_ARG_COUNT {len(args)}u
static const uint8_t pp_image[]={{{array}}};
static const uint64_t pp_args[]={{{values}}};
''')
        write_json(d/"smoke.json",{"name":"ppa-guest-function","steps":[
            {"log_contains":{"text":"PPA_FUNCTION_RETURNED","timeout":"20s"}}
        ]})
        manifest={"schema":SCHEMA,"isa":isa,"abi":graph["abi"],"code_sha256":sha,
                  "image_sha256":digest(data),"ram_bytes":ram_bytes,"ram_base":ram_base,
                  "steps":steps,"expected":expected,"services":bool(_services),"service_asset_sha256":digest(_asset),"hardware":"UNVERIFIED_ON_HW",
                  "files":{name:file_hash(d/name) for name in FILES}}
        write_json(d/"project.json",manifest)
        if p.exists() or p.is_symlink():
            raise FileExistsError(p)
        d.rename(p)
    return {"status":"project-generated","project":str(p),"manifest":manifest}


def build(project,*,native=False,trusted=False,timeout=300):
    if not trusted:
        raise ValueError("Review generated C and Makefile, then use --execute-trusted-build")
    p=Path(project).resolve()
    manifest_path=p/"project.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Missing regular project manifest")
    m=json.loads(manifest_path.read_text())
    if m.get("schema")!=SCHEMA or set(m.get("files",{}))!=set(FILES):
        raise ValueError("Unknown function project manifest")
    for name,sha in m["files"].items():
        if file_hash(p/name)!=sha:
            raise ValueError(f"Project hash mismatch: {name}")
    if native:
        arm=os.environ.get("DEVKITARM")
        pro=os.environ.get("DEVKITPRO")
        if not arm or not pro:
            raise ValueError("DEVKITARM and DEVKITPRO must be set")
        compiler=str(Path(arm)/"bin/arm-none-eabi-gcc")
        commands=[["make","-B","function.3dsx"]]
        artifact="function.3dsx"
    else:
        compiler="cc"
        artifact="function-host"
        commands=[[compiler,"-std=c99","-O2","-Wall","-Wextra","-Werror","runner.c","-lm","-o",artifact],["./"+artifact]]
    log=p/("native-build.log" if native else "host-build.log")
    env=dict(os.environ);env.setdefault("SOURCE_DATE_EPOCH","0")
    output=p/artifact
    targets=[output,log,p/("native-evidence.json" if native else "host-evidence.json")]
    if native: targets.append(p/"function.elf")
    if any(x.is_symlink() or (x.exists() and not x.is_file()) for x in targets):
        raise ValueError("Unsafe build output path")
    # Never accidentally certify a stale build.
    if output.exists(): output.unlink()
    with log.open("w",encoding="utf-8") as stream:
        for cmd in [[compiler,"--version"],*commands]:
            stream.write("$ "+" ".join(cmd)+"\n");stream.flush()
            result=subprocess.run(cmd,cwd=p,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=timeout)
            if result.returncode:
                return {"status":"failed","returncode":result.returncode,"log":str(log)}
    if not output.is_file():
        raise ValueError("Artifact missing")
    if native:
        with output.open("rb") as f:
            if f.read(4)!=b"3DSX":
                raise ValueError("Invalid 3DSX magic")
    evidence={"status":"native-built" if native else "host-executed","artifact":artifact,
              "sha256":file_hash(output),"log_sha256":file_hash(log),
              "project_sha256":file_hash(manifest_path),"hardware":"UNVERIFIED_ON_HW",
              "returncode":0}
    write_json(p/("native-evidence.json" if native else "host-evidence.json"),evidence)
    return evidence
