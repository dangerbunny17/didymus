"""The layout in different windows, and after a resize."""
import time

from common import check, equal, finish
from terminal import Terminal

MENU, END = "Select a test", "R = run again    M = menu    X = close"


def full_test(columns, lines):
    size = f"{columns}x{lines}"
    t = Terminal(columns, lines)
    check(f"{size}: the menu fits", t.wait(MENU) and all(
        text in t.text() for text in ("Full test", "Settings", "   Close")), t.text())
    check(f"{size}: title", "THIRD SEAL" in t.text() or "REV 6:5" in t.text(), t.text())
    t.press("9", END)
    check(f"{size}: tamper check, no menu", "Invented names" in t.text() and MENU not in t.scrollback() + t.text(), t.text())
    t.press("m", MENU)
    t.press("1", seconds=1)
    check(f"{size}: the full test ends", t.wait(END, 60), t.text())
    check(f"{size}: full test, no menu", MENU not in t.scrollback() + t.text(), t.text())
    results = t.text() if t.on_second else t.scrollback()
    for title in ("Path to 1.1.1.1", "World, ms", "Tamper check", "Call test, ms", "Speed, Mbps", "Average"):
        check(f"{size}: full test has {title}", title in results, results)
    # The normal screen also keeps the tamper check from before. The second screen has only the full test.
    equal(f"{size}: full test is there one time", (results.count("World, ms"), results.count("Tamper check")),
          (1, 1 if t.on_second else 2))
    equal(f"{size}: nothing is wider than the window", t.wrapped, 0)
    return t


def close(t, name):
    t.press("x")
    equal(f"{name}: X closes", t.closed(), 0)
    text = t.scrollback()
    check(f"{name}: results stay, no menu", not t.on_second and "World, ms" in text and MENU not in text, text)
    check(f"{name}: no error text", "Traceback" not in text, text)
    return text


for columns, lines in ((104, 52), (120, 30)):
    close(full_test(columns, lines), f"{columns}x{lines}")

t = full_test(213, 52)
check("213x52: results use the second screen", t.on_second)
for columns, lines in ((130, 52), (104, 52), (80, 30), (213, 52)):
    before = t.wrapped
    t.resize(columns, lines)
    time.sleep(1.2)
    t.wait(END)
    size, results = f"resize to {columns}x{lines}", t.text() if t.on_second else t.scrollback()
    check(f"{size}: results are complete", all(s in results for s in ("Tamper check", "Taipei", "Average")), results)
    check(f"{size}: the keys are shown", END in t.text(), t.text())
    equal(f"{size}: nothing is wider than the window", t.wrapped - before, 0)
check("back at 213x52: second screen again", t.on_second)
t.press("m", MENU)
t.resize(110, 30)
time.sleep(1)
check("the menu fits after a resize", t.wait(MENU) and "   Close" in t.text(), t.text())
check("settings fit after a resize", t.press("s", "Homelab file") and "   Back" in t.text(), t.text())
t.press("x", MENU)
t.press("x")
equal("close from the menu", t.closed(), 0)
check("close from the menu leaves no menu", MENU not in t.scrollback() and not t.on_second, t.scrollback())

t = Terminal(213, 52, transfer_seconds=1)          # resize while the test runs
t.wait(MENU)
t.press("4", seconds=1.5)
check("the speed test is running", END not in t.text() and MENU not in t.text(), t.text())
t.resize(120, 40)
check("resize during a test: it ends", t.wait(END, 60), t.text())
results = t.text() if t.on_second else t.scrollback()
check("resize during a test: results", "Average" in results and "Speed, Mbps" in results, results)
t.press("x")
equal("resize during a test: X closes", t.closed(), 0)

t = full_test(213, 35)
check("low window: results use the normal screen, which can scroll", not t.on_second)
equal("low window: results are there one time after X", close(t, "213x35").count("World, ms"), 1)
finish()
