"""Generate the host-checked guest adapter without invoking a host compiler."""
from pathlib import Path
import sys
from scripts.function_smoke import generate

if __name__ == "__main__":
    generate(Path(sys.argv[1]), "arm64")
