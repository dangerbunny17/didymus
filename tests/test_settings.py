"""The settings screen, and what it saves."""
import http.server
import os
import threading

from common import check, equal, finish, program as p
from terminal import ENTER, Terminal


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "1000000000")
        self.end_headers()

    def log_message(self, *_):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_address[1]}/1GB.bin"


def start(folder=None):
    t = Terminal(folder=folder)
    t.wait("Select a test")
    check("settings open", t.press("s", "Homelab file"), t.text())
    return t


def leave(t):
    check("X goes back to the menu", t.press("x", "Select a test"), t.text())
    t.press("x")
    equal("X closes", t.closed(), 0)
    check("no error text", "Traceback" not in t.scrollback(), t.scrollback())


def answer(t, key, *pairs):
    """Press a key of the menu, then answer each question. Pairs: (question, answer)."""
    asked, typed = True, key.encode()
    for question, text in pairs:
        asked = t.press(typed, question) and asked
        typed = text.encode() + ENTER
    return asked, typed


def change(name, t, key, pairs, wanted):
    asked, last = answer(t, key, *pairs)
    check(name, asked and t.press(last, wanted), t.text())


t = start()
change("homelab: a wrong address is not saved", t, "1", [("Address .Enter", "ftp://bad")], "Not saved: the address must start")
change("homelab: a good address is checked", t, "1", [("Address .Enter", url)], "Homelab file saved: it works, 1000 MB")
change("device: saved and checked", t, "2", [("Name, for example", "NAS"), ("Address, for example", "192.168.1.50")],
       "NAS saved: it answers")
change("seconds: 5", t, "6", [("Seconds for each", "5")], r"Seconds per test +5\b")
change("connections: 99 is too many", t, "7", [("Connections at the same", "99")], rf"  Connections +{p.STREAMS}\b")
change("servers: lock", t, "5", [], r"Lock servers +yes")
change("updates: turn off", t, "9", [], r"Ask about updates +never")
change("updates: turn on", t, "9", [], r"Ask about updates +yes")
check("update check", t.press("8", "Could not check for updates: no version"), t.text())
leave(t)
saved = t.config()
for key, wanted in (("homelab", url), ("devices", {"NAS": "192.168.1.50"}), ("seconds", 5), ("streams", p.STREAMS),
                    ("lock_servers", True)):
    equal(f"saved: {key}", saved.get(key), wanted)

t = start(t.folder)                 # a new start must read the saved settings
check("the settings are still there", t.wait(r"Add a device +NAS") and t.wait(r"Seconds per test +5\b"), t.text())
change("device: removed, small letters are OK", t, "3", [("Name .NAS", "nas")], "NAS removed")
change("homelab: removed", t, "1", [("Address .Enter", "off")], "Homelab file removed")
leave(t)
equal("saved: no devices", t.config().get("devices"), {})
equal("saved: no homelab", t.config().get("homelab"), "")

# ---- the update question, before the menu
os.environ["TEST_UPDATE"] = "1"
t = Terminal()
check("update: question and change", t.wait("Skip this version") and "99.0     A test change." in t.text(), t.text())
check("update: not now opens the menu", t.press("n", "Select a test"), t.text())
t.press("x")
equal("update: closes", t.closed(), 0)
t = Terminal(folder=t.folder)
check("update: not now is quiet until tomorrow", t.wait("Select a test") and "Skip this version" not in t.scrollback(), t.text())
t.press("x")
t.closed()
t = Terminal(columns=60, lines=16)
check("update: small window", t.wait("Skip this version") and "Update now" in t.text(), t.text())
check("update: skip", t.press("s", "Skipped version 99.0"), t.text())
t.press("x")
equal("update: closes after skip", t.closed(), 0)
finish()
