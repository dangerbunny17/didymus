#!/usr/bin/env python3
"""THIRD SEAL is now DIDYMUS. This file only starts didymus.py, so old commands still work."""
import runpy
import sys
from pathlib import Path

VERSION = "4.0"                    # older copies read this line when they look for an update

if __name__ == "__main__":
    program = Path(__file__).resolve().parent / "didymus.py"
    if not program.is_file():
        sys.exit("THIRD SEAL is now DIDYMUS. Get it at https://github.com/dangerbunny17/didymus")
    runpy.run_path(str(program), run_name="__main__")
