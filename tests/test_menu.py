"""The menu, with real key presses."""
from common import check, equal, finish
from terminal import CTRL_C, DOWN, ENTER, UP, Terminal

MENU, END = "Select a test", r"R = run again    M = menu    X = close"


def selected(key):
    return rf"^  > {key}   "


t = Terminal()
check("the menu opens", t.wait(MENU) and t.wait("X   Close"), t.text())
check("the first line is selected", t.wait(selected(1)), t.text())
check("down", t.press(DOWN, selected(2)), t.text())
check("5 fast key presses are all used", t.press(DOWN * 5, selected(7)), t.text())
check("a key that is not in the menu does nothing", t.press("q", selected(7)), t.text())
check("up", t.press(UP, selected(6)), t.text())
check("up from the first line goes to the last", t.press(UP * 6, selected("X")), t.text())
check("down from the last line goes to the first", t.press(DOWN, selected(1)), t.text())
t.press(UP, selected("X"))
t.press(ENTER)
equal("Enter on Close: exit code", t.closed(), 0)
check("Close leaves no menu", MENU not in t.scrollback(), t.scrollback())

for key, name, result in (("8", "world ping", "Taipei"), ("9", "tamper check", "Invented names answered +0 of 3"),
                          ("0", "call test", "Good for voice"), ("3", "network check", "Wi-Fi signal"),
                          ("h", "history", "")):
    t = Terminal()
    t.wait(MENU)
    check(f"{name}: runs", t.press(key, END) and t.wait(result), t.text())
    check(f"{name}: the menu is gone", MENU not in t.text(), t.text())
    t.press("x")
    equal(f"{name}: X closes", t.closed(), 0)

t = Terminal()
t.wait(MENU)
check("path: asks for the address", t.press("7", "Address or name"), t.text())
check("path: Enter uses 1.1.1.1", t.press(ENTER, END) and "Path to 1.1.1.1" in t.text(), t.text())
check("M opens the menu", t.press("m", MENU), t.text())
check("the menu remembers the line", t.wait(selected(7)), t.text())
check("tamper check", t.press("9", END) and t.scrollback().count("Invented names") == 1, t.scrollback())
check("R runs it again", t.press("r", END) and t.scrollback().count("Invented names") == 2, t.scrollback())
t.press("x")
equal("X closes", t.closed(), 0)
check("no error text", "Traceback" not in t.scrollback(), t.scrollback())

for columns, lines in ((104, 52), (213, 52)):      # list, and boxes
    t = Terminal(columns, lines, transfer_seconds=1)
    t.wait(MENU)
    t.press("4", seconds=1)
    check(f"Ctrl+C in a test at {columns}: says stopped", t.press(CTRL_C, "Stopped") and t.wait(END), t.text())
    check(f"Ctrl+C in a test at {columns}: the menu still works", t.press("m", MENU), t.text())
    t.press(CTRL_C)
    equal(f"Ctrl+C in the menu at {columns}: exit code", t.closed(), 0)
    check(f"Ctrl+C at {columns}: normal screen, no error text",
          not t.on_second and "Traceback" not in t.scrollback(), t.scrollback())
finish()
