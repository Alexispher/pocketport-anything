"""Generate and execute neutral guest C99 adapters."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from pocketport.function_ir import decode
from pocketport.function_c import emit

ROOT = Path(__file__).resolve().parents[1]
SCORE = {"arm64": "0000010b 0004000b c0035fd6",
         "x86-64": "8d0437 8d0440 c3"}


def generate(directory, isa):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "translated.c").write_text(emit(decode(bytes.fromhex(SCORE[isa]), isa)))
    shutil.copyfile(ROOT / "templates/3ds-homebrew/function/score.c", directory / "score.c")


def check(isa):
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp)
        generate(dst, isa)
        subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-fsanitize=undefined",
            "-I",str(ROOT/"examples/source-harness/generated"),str(dst/"score.c"),
            str(ROOT/"templates/3ds-homebrew/function/integration_check.c"),
            "-o",str(dst/"integration")],check=True,timeout=30)
        print(isa,subprocess.check_output([str(dst/"integration")],text=True,timeout=10).strip())


def main():
    for isa in SCORE:
        check(isa)
    if len(sys.argv)==2:
        generate(Path(sys.argv[1]),"arm64")


if __name__=="__main__":
    main()
