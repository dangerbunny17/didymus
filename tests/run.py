"""Run all tests: python3 tests/run.py [-v] [name ...]

A test file fails if a check fails, if it stops early, or if it takes too long.
On Windows, the tests that need a Linux or macOS terminal are skipped."""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEEDS_TERMINAL = {"test_menu", "test_screen", "test_settings"}
ALONE = {"test_traffic"}           # measures speed and delay, so nothing else can run


def run(name):
    with tempfile.TemporaryDirectory(prefix="thirdseal-test-", ignore_cleanup_errors=True) \
            if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory(prefix="thirdseal-test-") as folder:
        environment = {**os.environ, "THIRDSEAL_DIR": folder, "PYTHONUTF8": "1", "TERM": "xterm-256color"}
        for key in ("NO_COLOR", "COLUMNS", "LINES"):
            environment.pop(key, None)
        try:
            done = subprocess.run([sys.executable, str(HERE / f"{name}.py")], cwd=folder, env=environment,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240)
            text, code = done.stdout.decode("utf-8", "replace"), done.returncode
        except subprocess.TimeoutExpired as stop:
            text, code = (stop.stdout or b"").decode("utf-8", "replace") + "\nstopped after 240 s", 1
    end = re.search(r"^(\d+) checks, 0 failed\s*\Z", text, re.M)
    return name, text, code == 0 and end is not None and int(end.group(1)) > 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    wanted = [a.replace(".py", "") for a in sys.argv[1:] if a != "-v"]
    names = sorted(path.stem for path in HERE.glob("test_*.py"))
    unknown = set(wanted) - set(names)
    if unknown:
        sys.exit(f"No such test: {', '.join(sorted(unknown))}")
    names = wanted or names
    skipped = [n for n in names if os.name == "nt" and n in NEEDS_TERMINAL]
    names = [n for n in names if n not in skipped]
    bad = 0
    with ThreadPoolExecutor(1) as one, ThreadPoolExecutor(3) as three:
        for group, pool in (([n for n in names if n in ALONE], one), ([n for n in names if n not in ALONE], three)):
            for name, text, passed in pool.map(run, group):
                bad += not passed
                last = text.strip().splitlines()[-1] if text.strip() else "no output"
                print(f"{'ok  ' if passed else 'FAIL'}  {name:<15} {last}", flush=True)
                if not passed or "-v" in sys.argv:
                    print(text)
    for name in skipped:
        print(f"skip  {name:<15} needs Linux or macOS")
    sys.exit(1 if bad or not names else 0)


if __name__ == "__main__":
    main()
