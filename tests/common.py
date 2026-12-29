"""Shared by all tests. Import this first: it keeps the tests away from your real settings."""
import contextlib
import io
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
os.environ.setdefault("THIRDSEAL_DIR", tempfile.mkdtemp(prefix="thirdseal-test-"))

import thirdseal as program  # noqa: E402

# The real private file is beside thirdseal.py. Tests must never read, change or delete it.
program.PRIVATE_FILE = program.DATA_DIR / "test_private.json"

_results = []


def check(name, passed, detail=""):
    """Record one check. A false result makes the test file fail."""
    _results.append(bool(passed))
    print(("ok    " if passed else "FAIL  ") + name)
    if not passed and detail != "":
        print("      " + str(detail).replace("\n", "\n      "))


def equal(name, actual, expected):
    check(name, actual == expected, f"expected: {expected!r}\nactual:   {actual!r}")


def output(function, *values):
    """Run a function. Return (its result, the text it printed without color codes)."""
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        result = function(*values)
    return result, re.sub(r"\033\[[0-9;?]*[A-Za-z]", "", text.getvalue())


def finish():
    """Each test file ends with this. run.py needs the last line that it prints."""
    failed = _results.count(False)
    print(f"{len(_results)} checks, {failed} failed")
    sys.stdout.flush()
    os._exit(1 if failed or not _results else 0)     # do not wait for the test servers
