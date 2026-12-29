"""The change of name from THIRD SEAL to DIDYMUS: old settings, old commands and old update checks."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from common import check, equal, finish, program as p

REPO = Path(p.__file__).resolve().parent


def move(*folders):
    """Make these folders with a settings file, then move the settings. Return what is there after."""
    home = Path(tempfile.mkdtemp(prefix="didymus-test-"))
    p.DATA_DIR, p.OLD_DATA_DIRS = home / ".didymus", [home / ".thirdseal", home / ".netcheck"]
    for folder in folders:
        (home / folder).mkdir()
        (home / folder / "config.json").write_text(folder)
    p.move_old_settings()
    return {f.parent.name: f.read_text() for f in home.glob("*/config.json")}


equal("settings from .thirdseal move", move(".thirdseal"), {".didymus": ".thirdseal"})
equal("settings from .netcheck move", move(".netcheck"), {".didymus": ".netcheck"})
equal("the newest old settings are used", move(".netcheck", ".thirdseal"), {".didymus": ".thirdseal", ".netcheck": ".netcheck"})
equal("settings of DIDYMUS are not replaced", move(".didymus", ".thirdseal"),
      {".didymus": ".didymus", ".thirdseal": ".thirdseal"})
equal("a new user has no folder yet", move(), {})

done = subprocess.run([sys.executable, str(REPO / "thirdseal.py"), "--version"], stdout=subprocess.PIPE,
                      stderr=subprocess.STDOUT, timeout=30)
equal("the old command starts DIDYMUS", done.stdout.decode().strip(), f"DIDYMUS v{p.VERSION}")
old = re.search(r'^VERSION = "([\d.]+)"', (REPO / "thirdseal.py").read_text(encoding="utf-8"), re.M)
check("older copies find a new version", old and [int(n) for n in old.group(1).split(".")] > [3, 10])
finish()
