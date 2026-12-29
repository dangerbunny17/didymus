"""Keys on Windows, with a fake keyboard. The other terminal tests need Linux or macOS."""
import os
import sys
import types

from common import equal, finish, program as p

keys, sizes = [], []
keyboard = types.ModuleType("msvcrt")
keyboard.kbhit, keyboard.getwch = lambda: bool(keys), lambda: keys.pop(0)
sys.modules["msvcrt"] = keyboard
p.SYSTEM = "Windows"


def read(typed, **options):
    keys[:] = typed
    return p.read_key(flush=False, **options)


for name, typed, wanted in (("up", "\xe0H", "up"), ("down", "\xe0P", "down"), ("up, number pad", "\x00H", "up"),
                            ("Insert does nothing", "\xe0R", ""), ("number", "5", "5"), ("letters are small", "X", "x"),
                            ("Enter", "\r", "enter")):
    equal(f"Windows key: {name}", read(typed), wanted)
    equal(f"Windows key: {name}, all codes used", keys, [])
try:
    result = read("\x03", watch=True)
except KeyboardInterrupt:
    result = "stopped"
equal("Windows key: Ctrl+C", result, "stopped")

# Scroll keys during a test
keys[:] = "\xe0H\xe0P\xe0Ix\xe0Q\xe0G\xe0O\xe0R"
equal("Windows: scroll keys, other keys do nothing", p.scroll_keys(),
      ["up", "down", "page up", "page down", "home", "end"])
stopped = []
p._thread = types.SimpleNamespace(interrupt_main=lambda: stopped.append(True))
keys[:] = "\x03"
equal("Windows: Ctrl+C during a test stops it", (p.scroll_keys(), stopped), ([], [True]))

# The window changes from 200 to 100 columns while the program waits for a key.
small, large = os.terminal_size((100, 40)), os.terminal_size((200, 50))
p.shutil.get_terminal_size = lambda *_: sizes.pop(0) if len(sizes) > 1 else sizes[0]
sizes[:] = [large, large, small]
equal("Windows: resize", read("", watch=True), "resize")
sizes[:] = [large]
equal("Windows: a key while it looks for a resize", read("m", watch=True), "m")
finish()
