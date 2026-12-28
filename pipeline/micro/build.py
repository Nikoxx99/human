"""Generate each atlas specimen in a fresh process. Only dependency is NumPy."""

import os
import subprocess
import sys
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

NAMES = ("musculo", "nervio", "arteria", "piel", "hueso", "alveolo")
OUT = Path(__file__).resolve().parents[2] / "work" / "micro"


def build(name):
    import importlib

    from geometry import Specimen
    from validate import check

    specimen = Specimen()
    module = importlib.import_module(name)
    module.make(specimen)
    OUT.mkdir(parents=True, exist_ok=True)
    specimen.save(OUT / name, module.title, module.scale)
    check(name)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        for name in NAMES:
            subprocess.run([sys.executable, __file__, name], check=True)
    elif len(sys.argv) == 2 and sys.argv[1] in NAMES:
        build(sys.argv[1])
    else:
        sys.exit("build.py [" + "|".join(NAMES) + "]")
