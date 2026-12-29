"""Boxes in small windows during a test: the view follows the current test and can scroll."""
import contextlib
import io
import os
import re

import fake_network
from common import check, equal, finish, program as p

TITLES = ("Network", "Ping, ms", "Path to 1.1.1.1, ms", "World, ms", "Tamper check", "Call test, ms", "Speed, Mbps")
board, size = p.BOARD, [None]
board.on = True
p.shutil.get_terminal_size = lambda *_: size[0]


def screen(action, *values):
    """The lines that the program draws last."""
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        action(*values)
    text = text.getvalue().rpartition("\033[H")[2]
    return [line.rstrip() for line in re.sub(r"\033\[[0-9;?]*[A-Za-z]|\r", "", text).split("\n")]


for columns, lines in ((213, 52), (213, 35), (150, 45), (120, 30), (80, 24), (65, 15)):
    size[0], name = os.terminal_size((columns, lines)), f"{columns}x{lines}"
    board.run, board.panels, board.top, board.follow = {}, {}, 0, True
    board.plan = {title.split()[0].strip(","): title for title in TITLES}
    for title in TITLES:
        shown = screen(board.add, title)
        check(f"{name}: {title} is in view when it starts", any(f"─ {title} ─" in text for text in shown), shown)
        shown = screen(p.live, "  Waiting...")
        place = next((n for n, text in enumerate(shown) if "Waiting..." in text), 0)
        check(f"{name}: {title}, the progress is in its box, below the title", f"─ {title} ─" in shown[place - 1], shown)
        for number in range(9):
            shown = screen(board.write, f"{title} result {number}")
        check(f"{name}: {title}, a result replaces the progress", not any("Waiting" in text for text in shown), shown)
        check(f"{name}: {title}, the last result is in view", any(f"{title} result 8" in text for text in shown), shown)
        check(f"{name}: {title} fits the window", len(shown) <= lines and max(map(len, shown)) < columns, shown)
    everything = [re.sub(r"\033\[[0-9;]*m", "", text).rstrip() for text in board.lines()]
    if len(everything) <= lines - 1:
        check(f"{name}: no scroll text", not any("scroll" in text for text in shown), shown)
        continue
    shown = screen(board.scroll, ["home"])
    equal(f"{name}: Home shows the first line", shown[0], everything[0])
    seen = list(shown[:-2])
    for _ in range(len(everything) - len(seen)):
        shown = screen(board.scroll, ["down"])
        seen.append(shown[-3])
    equal(f"{name}: Down shows every line", seen, everything)
    equal(f"{name}: Down stops at the end", screen(board.scroll, ["down"]), shown)
    screen(board.scroll, ["home"])
    place = board.top
    screen(board.write, "one more result")
    equal(f"{name}: a new result does not move the view after a scroll", board.top, place)
    shown = screen(board.scroll, ["page down"] * 20)
    equal(f"{name}: PgDn goes to the end", shown[-3], [re.sub(r"\033\[[0-9;]*m", "", text).rstrip() for text in board.lines()][-1])
    shown = screen(board.scroll, ["end"])
    check(f"{name}: End goes back to the current test", any("one more result" in text for text in shown), shown)

# The progress of a download has the same columns as its result.
size[0] = os.terminal_size((80, 30))
screen(board.add, "Speed, Mbps")
start = f"{'Ashburn, RackNerd':<24} {'11':>4}"
shown = [t for t in screen(p.transfer_progress, "Download: Ashburn", start, False, 595.4, 0.5) if "Ashburn" in t][0]
result = [t for t in screen(p.row, "Ashburn, RackNerd", f"{'11':>4} {595.4:6.1f}   587   600", 24) if "Ashburn" in t][0]
equal("the speed is in the column of the average", shown.index("595.4"), result.index("595.4"))
equal("the boxes keep their width with a progress bar", len(shown), len(result))

# Complete runs, from the first test to the average, also on Windows.
class Window(io.StringIO):
    def isatty(self):
        return True


fake_network.install(0)
for columns, lines in ((213, 52), (120, 30), (70, 20)):
    for option in ("--full", "--quick", "--health", "--speed"):
        size[0], text, error = os.terminal_size((columns, lines)), Window(), None
        with contextlib.redirect_stdout(text):
            try:
                p.main(True, [option])
            except Exception as fault:
                error = repr(fault)
            board.close(keep=False)
        equal(f"{columns}x{lines}: {option} ends without an error", error, None)
        check(f"{columns}x{lines}: {option} shows the average", "Average" in text.getvalue())

# A slow step shows what it waits for, and counts. A step without a text also shows that it runs.
fast = p.connection_info


def slow():
    p.time.sleep(2.4)
    p.live("  Short text...")
    p.BOARD.write("a result")
    p.time.sleep(1.4)
    return fast()


p.connection_info = slow
for option, wanted in (("--health", "Looking up your adapter and router... 2 s"), ("--speed", "Looking up your adapter... 2 s")):
    size[0], text = os.terminal_size((120, 45)), Window()
    if option == "--speed":
        p.connection_info = lambda: p.time.sleep(2.4) or fast()
    with contextlib.redirect_stdout(text):
        p.main(True, [option])
        board.close(keep=False)
    plain = re.sub(r"\033\[[0-9;?]*[A-Za-z]", "", text.getvalue())
    check(f"{option}: shows what it waits for, with seconds", wanted in plain, plain[:3000])
    check(f"{option}: a wait without a text", option == "--speed" or "Working... 1 s" in plain)
    check(f"{option}: no progress in the results", "Looking up" not in plain[-3000:] and "Working" not in plain[-3000:])
finish()
