"""Trusted local upstream recompilation adapter; no downloads or game execution.

Wrap directory-oriented upstream tools into a single private ZIP for PPA
run-recipe. The operator reviews tools, licenses, dependencies and configs.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

MAX_FILES = 50000
MAX_BYTES = 512 * 1024 * 1024
TOKEN = re.compile(r"@[A-Z][A-Z0-9_]{0,63}@")

def regular(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError("Expected regular input: " + str(p))
    return p.resolve(strict=True)

def render_template(path, output, bindings):
    p = regular(path)
    if p.stat().st_size > 1024 * 1024:
        raise ValueError("Config template exceeds limit")
    text = p.read_text(encoding="utf-8")
    values = {"@OUTPUT@": str(output)}
    for name, value in bindings:
        token = "@" + name + "@"
        if not TOKEN.fullmatch(token) or token in values:
            raise ValueError("Invalid or duplicate template binding")
        values[token] = str(regular(value))
    found = set(TOKEN.findall(text))
    if found != set(values):
        raise ValueError("Template must use OUTPUT and exactly the declared bindings")
    # Tokens occupy a complete TOML string value, without surrounding quotes.
    return TOKEN.sub(lambda m: json.dumps(values[m.group()], ensure_ascii=False), text)

def bundle(root, output):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Missing or unsafe generated output directory")
    files = []
    count = total = visited = 0
    for current, dirs, names in os.walk(root, followlinks=False):
        visited += 1
        if visited > MAX_FILES:
            raise ValueError("Generated directory budget exceeded")
        for name in dirs:
            if (Path(current) / name).is_symlink():
                raise ValueError("Symlinked generated directory")
        for name in names:
            p = Path(current) / name
            if p.is_symlink() or not p.is_file():
                raise ValueError("Unsafe generated file")
            count += 1
            total += p.stat().st_size
            if count > MAX_FILES or total > MAX_BYTES:
                raise ValueError("Generated output exceeds bundle budget")
            rel = p.relative_to(root).as_posix()
            if "\\" in rel or ":" in rel:
                raise ValueError("Unsafe archive member name")
            files.append((rel,p))
    if not any(p.suffix.lower() in (".c",".cc",".cpp",".cxx") and p.stat().st_size for _,p in files):
        raise ValueError("No nonempty generated C/C++ output")
    if len({name.casefold() for name,_ in files}) != len(files):
        raise ValueError("Case-colliding archive member")
    output = Path(output)
    # Publish without overwrite; remove our own incomplete file on failure.
    with output.open("xb") as stream:
        try:
            with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as z:
                for rel,p in sorted(files):
                    info = zipfile.ZipInfo(rel, (1980,1,1,0,0,0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = 0o100644 << 16
                    with z.open(info,"w") as dst, p.open("rb") as src:
                        for block in iter(lambda:src.read(1024*1024), b""):
                            dst.write(block)
        except BaseException:
            stream.close()
            output.unlink()
            raise
    return {"files":count,"uncompressed_bytes":total}

def run(mode, output, *, trusted=False, tool=None, config=None, context=None,
        bindings=(), elf=None, loader=None, lifter=None, timeout=900):
    if not trusted:
        raise ValueError("Explicit --execute-trusted-tools required; no sandbox")
    if type(timeout) is not int or not 1<=timeout<=1700:
        raise ValueError("Invalid subprocess timeout")
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(str(output))
    def invoke(args, cwd):
        subprocess.run([str(x) for x in args], cwd=cwd, check=True, timeout=timeout)
    with tempfile.TemporaryDirectory(prefix="ppa-recomp-") as tmp:
        work=Path(tmp)
        generated=work/"generated"
        generated.mkdir()
        if mode in ("n64","xenon"):
            if not tool or not config or (mode=="xenon" and not context):
                raise ValueError("Missing upstream tool, template or Xenon context")
            if mode=="n64" and context:
                raise ValueError("Unexpected Xenon context for N64")
            conf=work/"config.toml"
            conf.write_text(render_template(config,generated,bindings),encoding="utf-8")
            args=[regular(tool),conf]
            if mode=="xenon": args.append(regular(context))
            invoke(args,work)
        elif mode=="psx2ctr":
            if not tool or not config or not elf:
                raise ValueError("Missing PSX2CTR lifter, game config or authorized PS-X EXE")
            if bindings or context or loader or lifter:
                raise ValueError("Unexpected PSX2CTR arguments")
            invoke([sys.executable, regular(tool), "--config", regular(config),
                    "--exe", regular(elf), "--out", generated], work)
        elif mode=="ps3":
            if not elf or not loader or not lifter:
                raise ValueError("Missing authorized ELF or upstream Python scripts")
            if bindings or tool or config or context:
                raise ValueError("Unexpected config arguments for PS3")
            elf=regular(elf)
            metadata=work/"metadata"
            metadata.mkdir()
            invoke([sys.executable,regular(loader),elf,"-o",metadata],work)
            funcs=regular(metadata/(elf.stem+".functions.json"))
            imports=regular(metadata/(elf.stem+".imports.json"))
            invoke([sys.executable,regular(lifter),elf,"--functions",funcs,
                    "--hle-stubs",imports,"--output",generated],work)
        else:
            raise ValueError("Unknown recompilation provider")
        return {"provider":mode,"status":"generated-code-bundled",**bundle(generated,output),
                "scope":"Private upstream output; not compiled or validated gameplay"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("provider",choices=("n64","xenon","ps3","psx2ctr"))
    p.add_argument("--out",required=True)
    p.add_argument("--tool")
    p.add_argument("--config")
    p.add_argument("--context")
    p.add_argument("--bind",action="append",nargs=2,default=[])
    p.add_argument("--elf")
    p.add_argument("--loader")
    p.add_argument("--lifter")
    p.add_argument("--timeout",type=int,default=900)
    p.add_argument("--execute-trusted-tools",action="store_true")
    a=p.parse_args()
    print(json.dumps(run(a.provider,a.out,trusted=a.execute_trusted_tools,tool=a.tool,
                         config=a.config,context=a.context,bindings=a.bind,elf=a.elf,
                         loader=a.loader,lifter=a.lifter,timeout=a.timeout),sort_keys=True))
if __name__=="__main__":
    main()
