"""Boxes in small windows during a test: the view follows the current test and can scroll."""
import contextlib
import io
import os
import re

from common import check, equal, finish, program as p

TITLES = ("Network", "Ping, ms", "Path to 1.1.1.1, ms", "World, ms", "Tamper check", "Call test, ms", "Speed, Mbps")
board, size = p.BOARD, [None]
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
        for number in range(9):
            shown = screen(board.write, f"{title} result {number}")
        check(f"{name}: {title}, the last result is in view", any(f"{title} result 8" in text for text in shown), shown)
        check(f"{name}: {title} fits the window", len(shown) <= lines - 1 and max(map(len, shown)) < columns, shown)
    everything = [re.sub(r"\033\[[0-9;]*m", "", text).rstrip() for text in board.lines()]
    if len(everything) <= lines - 2:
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
finish()
