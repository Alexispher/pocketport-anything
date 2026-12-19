"""Generate executable score adapters and test the original gameplay path."""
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


def main():
    for isa in SCORE:
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp)
            generate(dst, isa)
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-fsanitize=undefined",
                "-I",str(ROOT/"runtime/core"),"-I",str(ROOT/"examples/source-port/generated"),
                str(dst/"score.c"),str(ROOT/"runtime/core/pp_game.c"),
                str(ROOT/"templates/3ds-homebrew/function/game_check.c"),"-o",str(dst/"game")],check=True)
            print(isa,subprocess.check_output([str(dst/"game")],text=True).strip())
    if len(sys.argv)==2:
        generate(Path(sys.argv[1]),"arm64")


if __name__=="__main__":
    main()
