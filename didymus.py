#!/usr/bin/env python3
# This project was vibecoded — built with Claude (Anthropic) as the implementation engine.
# The product vision, design, and workflow logic are human; the code is AI-assisted.
"""
DIDYMUS - network test for the terminal.

  python didymus.py                menu
  python didymus.py --full         network, path, world, tamper, call and speed
  python didymus.py --quick        network check and one short speed test
  python didymus.py --health       network check only (fast, almost no data)
  python didymus.py --speed        speed test only

  python didymus.py --live         ping graph that stays open and records each drop
  python didymus.py --throttle     60 s download graph; uses a lot of data
  python didymus.py --path [HOST]  each stop on the way, and who owns it
  python didymus.py --world        ping to cities around the world
  python didymus.py --tamper       does this network change your traffic?
  python didymus.py --call         voice call test: jitter, lost and late packets
  python didymus.py --settings     your homelab, devices, servers and test length
  python didymus.py --update       check for a new version
  python didymus.py --history      show past results

  python didymus.py --add NAS 192.168.1.50        also ping this device
  python didymus.py --add Plex 192.168.1.60:32400 also check this port
  python didymus.py --remove NAS
  python didymus.py --servers      find the closest speed test servers again
  python didymus.py --homelab URL  also download this private test file
  python didymus.py --homelab off

Python 3.8 or later. No other packages. Windows, Linux and macOS.
Results stay on this computer, in the .didymus folder in your home folder.
Test data stays in memory and is discarded. It is not written to a drive.
At the end: R = run again, M = menu, X = close. With --no-wait there is no menu and
no wait at the end (for scripts).
"""
import _thread
import argparse
import ast
import atexit
import ctypes
import http.client
import ipaddress
import json
import math
import os
import platform
import random
import re
import select
import shutil
import socket
import ssl
import statistics
import struct
import subprocess
import sys
import textwrap
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit

VERSION = "5.3.2"            # big change . new feature . fix
# What each version changed, newest first. The update screen of older copies shows this.
CHANGES = {
    "5.3.2": "The Bible reference is gone from the title card, because the quote works fine without it.",
    "5.3.1": "The time now counts while the test runs, in the corner of the Average box, so you don't have to wait "
             "for the end to see it. I also rewrote these notes, because some of them were hard to follow.",
    "5.3.0": "When a test is done, the last line tells you how long it took.",
    "5.2.0": "The network check is faster on Windows, because DIDYMUS doesn't need PowerShell to find your adapter "
             "and router anymore. It also spends less time waiting on networks that block pings.",
    "5.1.0": "The path test (7) now shows where each router is, and it tells you if the address itself didn't answer. "
             "You can also paste a full web address instead of just the name.",
    "5.0.1": "The Vultr server in New Jersey is gone, because it was slow and made good connections look bad.",
    "5.0": "The full test is a lot faster, because the small tests now run at the same time. "
           "DIDYMUS also looks for a new version every time you open the menu.",
    "4.9": "The logo is now blue and purple to match your speeds, and its edges are smoother.",
    "4.8": "Every box now tells you what it's waiting for and counts the seconds, so you can see it's still running.",
    "4.7": "The safety check that came with 4.6 didn't understand some Windows folder names, so this version fixes it.",
    "4.6": "Messages above the menu don't disappear in a small window anymore. Updating is also safer.",
    "4.5": "DIDYMUS can now tell you about a new version and update itself. If you don't want that, "
           "you can turn it off in Settings.",
}

# ---------------------------------------------------------------- settings
# Used if the private file has "servers": "fixed", or if no close server is found.
DOWNLOADS = [
    ("RackNerd, Ashburn VA", "https://lg-ash.racknerd.com/test_files/1GB.test"),
    ("Hetzner, Ashburn VA", "https://ash-speed.hetzner.com/1GB.bin"),
    ("Cloudflare, nearest", "https://speed.cloudflare.com/__down?bytes=50000000"),
]
BACKUPS = [
    ("SpeedyPage, Ashburn VA", "https://ash.lg.speedypage.com/1000MB.test"),
]
# Company, region, then city = code or file address. The closest are used.
SERVER_GROUPS = [
    ("DataPacket", "http://{}.download.datapacket.com/1000mb.bin", {
        "NA": {"Ashburn": "ash", "Atlanta": "atl", "Boston": "bos", "Chicago": "chi", "Dallas": "dal",
               "Denver": "den", "Houston": "hou", "Los Angeles": "lax", "Miami": "mia", "New York": "nyc",
               "San Jose": "sjc", "Seattle": "sea", "Toronto": "tor", "Vancouver": "van"},
        "LA": {"Bogota": "bog", "Buenos Aires": "eze", "Lima": "lim", "Queretaro": "qro",
               "Santiago": "scl", "Sao Paulo": "sao"},
        "EU": {"Amsterdam": "ams", "Athens": "ath", "Dublin": "dub", "Frankfurt": "fra", "Lisbon": "lis",
               "London": "lon", "Madrid": "mad", "Milan": "mil", "Oslo": "osl", "Paris": "par",
               "Stockholm": "sto", "Vienna": "vie", "Warsaw": "war"},
        "ME": {"Fujairah": "fjr", "Istanbul": "ist", "Johannesburg": "jnb", "Lagos": "los", "Tel Aviv": "tlv"},
        "AS": {"Hong Kong": "hkg", "Kuala Lumpur": "kul", "Singapore": "sgp", "Tokyo": "tyo"},
        "OC": {"Auckland": "akl", "Melbourne": "mel", "Sydney": "syd"}}),
    # Not New Jersey: 127 Mbps when servers near it gave 450 to 600.
    ("Vultr", "https://{}-ping.vultr.com/vultr.com.1000MB.bin", {
        "NA": {"Atlanta": "ga-us", "Chicago": "il-us", "Dallas": "tx-us", "Honolulu": "hon-hi-us",
               "Los Angeles": "lax-ca-us", "Miami": "fl-us", "Seattle": "wa-us",
               "Silicon Valley": "sjo-ca-us", "Toronto": "tor-ca"},
        "LA": {"Mexico City": "mex-mx", "Santiago": "scl-cl", "Sao Paulo": "sao-br"},
        "EU": {"Amsterdam": "ams-nl", "Frankfurt": "fra-de", "London": "lon-gb", "Madrid": "mad-es",
               "Paris": "par-fr", "Stockholm": "sto-se", "Warsaw": "waw-pl"},
        "ME": {"Johannesburg": "jnb-za", "Tel Aviv": "tlv-il"},
        "AS": {"Bangalore": "blr-in", "Delhi": "del-in", "Mumbai": "bom-in", "Osaka": "osk-jp",
               "Seoul": "sel-kor", "Singapore": "sgp", "Tokyo": "hnd-jp"},
        "OC": {"Melbourne": "mel-au", "Sydney": "syd-au"}}),
    ("Hetzner", "https://{}-speed.hetzner.com/1GB.bin", {
        "NA": {"Ashburn": "ash", "Hillsboro": "hil"},
        "EU": {"Falkenstein": "fsn1", "Helsinki": "hel1", "Nuremberg": "nbg1"},
        "AS": {"Singapore": "sin"}}),
    ("RackNerd", "https://lg-{}.racknerd.com/test_files/1GB.test", {
        "NA": {"Ashburn": "ash", "Atlanta": "atl", "Chicago": "chi", "Dallas": "dal", "New York": "ny",
               "San Jose": "sj", "Seattle": "sea", "Toronto": "tor"},
        "EU": {"Amsterdam": "ams", "Dublin": "dub", "Strasbourg": "fr"}}),
    ("SpeedyPage", "https://{}.lg.speedypage.com/1000MB.test", {
        "NA": {"Ashburn": "ash", "Los Angeles": "la"},
        "EU": {"Amsterdam": "ams", "London": "lon", "Stockholm": "sto"},
        "AS": {"Singapore": "sg", "Tokyo": "tyo"}, "OC": {"Sydney": "syd"}}),
    ("Arch Linux", "https://{}/iso/latest/archlinux-x86_64.iso", {
        "ME": {"Nairobi": "archlinux.mirror.liquidtelecom.com"},
        "AS": {"Taipei": "taipei.mirror.pkgbuild.com"}}),
]
SERVERS = [(f"{city}, {company}", region, address.format(code))
           for company, address, regions in SERVER_GROUPS
           for region, cities in regions.items() for city, code in cities.items()]
# Regions to measure, for a user in each region. A border can be close.
NEAR = {"NA": "NA LA", "LA": "LA NA", "EU": "EU ME", "ME": "ME EU AS", "AS": "AS OC ME", "OC": "OC AS NA"}
COUNTRIES = {
    "NA": "US CA GL BM PM",
    "LA": "MX GT BZ SV HN NI CR PA CU JM HT DO PR BS BB TT GD LC VC AG DM KN AI VG VI KY TC AW CW BQ SX GP MQ "
          "MF BL CO VE GY SR GF EC PE BO BR PY UY AR CL FK",
    "EU": "GB IE FR DE NL BE LU CH AT IT ES PT AD MC SM VA MT GI DK SE NO FI IS FO AX EE LV LT PL CZ SK HU SI HR "
          "BA RS ME MK AL XK GR BG RO MD UA BY RU GG JE IM LI SJ",
    "ME": "TR CY IL PS LB SY JO IQ IR KW SA BH QA AE OM YE EG LY TN DZ MA EH MR ML NE TD SD SS ER DJ ET SO SN GM "
          "GW GN SL LR CI GH TG BJ BF NG CM GQ GA CG CD CF AO ZM MW MZ ZW BW NA ZA LS SZ KE UG TZ RW BI MG MU RE "
          "SC KM YT CV ST SH GE AM AZ",
    "AS": "IN PK BD NP BT LK MV AF KZ KG TJ TM UZ MN CN HK MO TW JP KR KP MM TH LA KH VN MY SG BN ID PH TL IO",
    "OC": "AU NZ PG FJ SB VU NC PF WS AS TO TV KI NR FM MH PW GU MP CK NU TK WF NF CX CC",
}
# Measured 24 Mbps on a 300 Mbps connection. Used only if this many ms closer.
SLOW_COMPANY, SLOW_MS = "DataPacket", 25
# Ordinary downloads that an ISP cannot easily treat as a speed test. One at random.
ORDINARY = [
    ("Rocky Linux", "https://dl.rockylinux.org/pub/rocky/9/isos/x86_64/Rocky-9-latest-x86_64-minimal.iso"),
    ("Linux Kernel", "https://mirrors.edge.kernel.org/archlinux/iso/latest/archlinux-x86_64.iso"),
    ("Maryland", "https://mirror.umd.edu/archlinux/iso/latest/archlinux-x86_64.iso"),
    ("Clouvider", "https://ash.mirrors.clouvider.net/almalinux/9/isos/x86_64/AlmaLinux-9-latest-x86_64-minimal.iso"),
]
# These work well from everywhere.
ORDINARY_WORLD = [ORDINARY[0], ORDINARY[1],
                  ("Arch Linux", "https://geo.mirror.pkgbuild.com/iso/latest/archlinux-x86_64.iso")]
# With a port: time a connection, because the server blocks ping.
WORLD = [
    ("New York", "194.33.45.192", None),
    ("Chicago", "193.239.236.131", None),
    ("Dallas", "2.56.188.136", None),
    ("San Antonio", "southcentralus.livediagnostics.monitor.azure.com", 443),
    ("Phoenix", "45.86.208.131", None),
    ("San Francisco area", "dynamodb.us-west-1.amazonaws.com", 443),
    ("London", "5.180.211.133", None),
    ("Frankfurt", "91.199.118.184", None),
    ("Tokyo", "dynamodb.ap-northeast-1.amazonaws.com", 443),
    ("Seoul", "dynamodb.ap-northeast-2.amazonaws.com", 443),
    ("Taipei", "dynamodb.ap-east-2.amazonaws.com", 443),
]
CALL_SERVERS = [("Cloudflare", "stun.cloudflare.com", 3478), ("Google", "stun.l.google.com", 19302)]
CALL_LATE = 300                # ms, round trip. A call sounds bad after this
UPLOADS = [("Cloudflare, nearest", "https://speed.cloudflare.com/__up")]
UPLOAD_CHUNK = 25_000_000      # bytes in each upload request
PING_TARGETS = [("Cloudflare", "1.1.1.1"), ("Google", "8.8.8.8"), ("Quad9", "9.9.9.9")]
LATENCY_TARGET = ("1.1.1.1", 443)
TRACE_URLS = ["https://1.1.1.1/cdn-cgi/trace", "https://www.cloudflare.com/cdn-cgi/trace"]
DNS_NAMES = ["wikipedia.org", "github.com", "debian.org"]
NTP_SERVERS = ["time.cloudflare.com", "162.159.200.1", "time.google.com"]
STREAMS = 6                    # connections at the same time
SECONDS = 8                    # measured time for each speed test
WARMUP = 2                     # seconds to ignore while the speed increases

DATA_DIR = Path(os.environ.get("DIDYMUS_DIR", str(Path.home() / ".didymus")))
OLD_DATA_DIRS = [Path.home() / ".thirdseal", Path.home() / ".netcheck"]      # older names of the program
CONFIG_FILE = DATA_DIR / "config.json"
HISTORY_FILE = DATA_DIR / "history.jsonl"
DROPS_FILE = DATA_DIR / "drops.log"
# Private settings. Keep this file out of GitHub.
# Example: {"homelab": "https://...", "servers": "fixed"}
PRIVATE_FILE = Path(__file__).resolve().parent / "didymus_private.json"
if not PRIVATE_FILE.exists() and PRIVATE_FILE.with_name("thirdseal_private.json").exists():
    PRIVATE_FILE = PRIVATE_FILE.with_name("thirdseal_private.json")            # the old name still works
UPDATE_URL = "https://raw.githubusercontent.com/dangerbunny17/didymus/main/didymus.py"
HOME_PAGE = "https://github.com/dangerbunny17/didymus"
USER_AGENT = "Mozilla/5.0 (didymus; personal speed test)"
SYSTEM = platform.system()

# ---------------------------------------------------------------- output
COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ
FULL_COLOR = SYSTEM == "Windows" or os.environ.get("COLORTERM") in ("truecolor", "24bit")
ACCENT = "38;5;252"            # titles
FRAME = "38;2;107;114;128" if FULL_COLOR else "38;5;243"      # the frame of the logo
DOWN, UP, GRAY, BOLD = "38;5;80", "38;5;176", "90", "1"
VERDICTS = {"good": "38;5;114", "fair": "38;5;215", "bad": "38;5;203"}   # green, orange, red
ERROR_MARK = "no answer: "
DIVIDER = "---"                # a line of a box that becomes a divider


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if COLOR else text


def visible(text):
    """Width of a text without color codes."""
    return len(re.sub(r"\033\[[0-9;]*m", "", text))


def pad(text, width):
    return text + " " * (width - visible(text))


def bar(value, top, width):
    """A horizontal bar, exact to 1/8 of a character."""
    if not sys.stdout.isatty():
        return ""
    eighths = max(1, round(min(1.0, value / top) * width * 8)) if top else 0
    return "\u2588" * (eighths // 8) + (" \u258f\u258e\u258d\u258c\u258b\u258a\u2589"[eighths % 8] if eighths % 8 else "")


# Large digits, 3 by 5 dots, 2 dots per character.
DOTS = {"0": (7, 5, 5, 5, 7), "1": (2, 6, 2, 2, 7), "2": (7, 1, 7, 4, 7), "3": (7, 1, 7, 1, 7),
        "4": (5, 5, 7, 1, 1), "5": (7, 4, 7, 1, 7), "6": (7, 4, 7, 5, 7), "7": (7, 1, 1, 1, 1),
        "8": (7, 5, 7, 5, 7), "9": (7, 5, 7, 1, 7), "-": (0, 0, 7, 0, 0), ".": (0, 0, 0, 0, 1)}


def large(text):
    """Return a number as 3 lines of large digits."""
    lines = []
    for top in (0, 2, 4):
        out = ""
        for char in text:
            dots = DOTS[char] + (0,)
            for bit in ((1,) if char == "." else (4, 2, 1)):
                out += " \u2580\u2584\u2588"[bool(dots[top] & bit) + 2 * bool(dots[top + 1] & bit)]
            out += " "
        lines.append(out)
    return lines


def tint(text):
    """Color the columns of a graph line, but not its scale."""
    scale, mark, columns = text.partition("|")
    return scale + mark + paint(columns, DOWN) if mark else text


# Saint Thomas's square and spear. One letter = one dot, 2 by 2 dots per character.
LOGO = """
...................HH...................
..................HHHH..................
.................HHLLHH.................
................HHLLLLHH................
...............HHHHHHHHHH...............
..................SSSS..................
.................EEEEEE.................
...............EEEEAAEEEE...............
.............EEEEAAAAAAEEEE.............
...........EEEEAAASSSSAAAEEEE...........
.........EEEEAAAA.SSSS.AAAAEEEE.........
.......EEEEAAAA...SSSS...AAAAEEEE.......
.....EEEEAAAA.....SSSS.....AAAAEEEE.....
......AAAAA.......SSSS.......AAAAA......
""".split()
LOGO_COLORS = {"H": ("2;198;120;221", "5;176"), "L": ("2;236;196;247", "5;225"), "S": ("2;154;95;176", "5;97"),
               "E": ("2;127;220;236", "5;116"), "A": ("2;47;157;179", "5;37")}
LOGO_COLORS = {letter: colors[0 if FULL_COLOR else 1] for letter, colors in LOGO_COLORS.items()}
QUARTERS = " \u2598\u259d\u2580\u2596\u258c\u259e\u259b\u2597\u259a\u2590\u259c\u2584\u2599\u259f\u2588"

TITLE = r'''
██████  ██ ██████  ██    ██ ███    ███ ██    ██ ███████
██   ██ ██ ██   ██  ██  ██  ████  ████ ██    ██ ██
██   ██ ██ ██   ██   ████   ██ ████ ██ ██    ██ ███████
██   ██ ██ ██   ██    ██    ██  ██  ██ ██    ██      ██
██████  ██ ██████     ██    ██      ██  ██████  ███████
'''.strip("\n").splitlines()


QUOTE = "\"Unless I see the nail marks... I will not believe.\""


def logo():
    """The logo as 7 lines of 20 columns. One character can show two colors."""
    lines = []
    for upper, lower in zip(LOGO[::2], LOGO[1::2]):
        text = ""
        for x in range(0, len(upper), 2):
            dots = upper[x:x + 2] + lower[x:x + 2]
            front, *back = sorted(set(dots) - {"."}) or "."
            if front == ".":
                text += " "
                continue
            color = f"38;{LOGO_COLORS[front]}" + (f";48;{LOGO_COLORS[back[0]]}" if back else "")
            text += paint(QUARTERS[sum(1 << i for i, dot in enumerate(dots) if dot == front or not COLOR and dot != ".")],
                          color)
        lines.append(text)
    return lines


CARD = 86                      # width of the title card with the logo


def framed_banner(columns=CARD, height=9):
    """The title card. Narrower than CARD: no logo."""
    version, width = f"v{VERSION}", columns - 2
    body = [paint(text, BOLD) for text in TITLE] + ["", " " + QUOTE]
    if columns < CARD:
        body = ["  " + text for text in body]
    else:
        left = " " * (2 + (columns - CARD) // 2)
        body = [left + mark + "   " + text for mark, text in zip(logo(), body)]
    above = (height - 2 - len(body)) // 2
    body = [""] * above + body + [""] * (height - 2 - len(body) - above)
    top = "\u2550" * (width - len(version) - 6) + f"[ {version} ]\u2550\u2550"
    end = "\u2550" * (width - 10) + "/" * 8 + "\u2550\u2550"
    side = paint("\u2551", FRAME)
    return ([paint("\u2554" + top + "\u2557", FRAME)] + [side + pad(text, width) + side for text in body]
            + [paint("\u255a" + end + "\u255d", FRAME)])


def banner(short=False):
    size = shutil.get_terminal_size((80, 20))
    if short:
        lines = [f"  DIDYMUS v{VERSION}"]
    elif size.columns >= CARD + 4:
        lines = ["  " + text for text in framed_banner()]
    elif size.columns >= 60:       # the logo above the title, if there is space
        lines = [" " * 19 + text for text in logo()] + [""] if size.lines >= 40 else []
        lines += ["  " + paint(text, BOLD) for text in TITLE] + ["", "  " + QUOTE, f"  v{VERSION}"]
    else:
        lines = [f"  DIDYMUS v{VERSION}"]
    print("\n" + "\n".join(text.rstrip() for text in lines) + "\n")


_second_screen = False


def second_screen(on):
    """The terminal's second screen has no scroll history, so nothing stays after it closes."""
    global _second_screen
    if on != _second_screen and sys.stdout.isatty():
        _second_screen = on
        sys.stdout.write("\033[?1049h\033[H\033[J" if on else "\033[?1049l")
        sys.stdout.flush()


atexit.register(second_screen, False)


def clear_screen():
    """Old results move up into the scroll history."""
    if sys.stdout.isatty():
        lines = 0 if _second_screen else shutil.get_terminal_size((80, 20)).lines
        sys.stdout.write("\n" * lines + "\033[H\033[J")


def clip(text, width):
    """Cut a text to a width, without counting color codes."""
    if visible(text) <= width:
        return text
    out = ""
    for part in re.split(r"(\033\[[0-9;]*m)", text):
        if part.startswith("\033"):
            out += part
        else:
            out += part[:width]
            width -= len(part[:width])
    return out


SCROLL_KEYS = {"H": "up", "P": "down", "I": "page up", "Q": "page down", "G": "home", "O": "end",      # Windows
               "[A": "up", "OA": "up", "[B": "down", "OB": "down", "[5~": "page up", "[6~": "page down",
               "[H": "home", "OH": "home", "[1~": "home", "[F": "end", "OF": "end", "[4~": "end"}


def scroll_keys():
    """Scroll keys pressed during a test. Terminals send the mouse wheel as arrow keys."""
    if SYSTEM == "Windows":
        import msvcrt
        time.sleep(0.03)
        found = []
        while msvcrt.kbhit():
            key = msvcrt.getwch()
            if key == "\x03":
                _thread.interrupt_main()
            elif key in "\x00\xe0":
                found.append(SCROLL_KEYS.get(msvcrt.getwch(), ""))
        return [name for name in found if name]
    if not select.select([sys.stdin], [], [], 0.05)[0]:
        return []
    data = os.read(sys.stdin.fileno(), 1024)
    if not data:
        raise EOFError
    codes = re.findall(r"\x1b([\[O](?:[A-Z]|[0-9]+~))", data.decode("utf-8", "replace"))
    return [SCROLL_KEYS[code] for code in codes if code in SCROLL_KEYS]


class Dashboard:
    """Results in boxes. Scrolls if the window is too small."""
    # First words of the titles. Panels in one group are stacked.
    ROWS = ((("Speed",), ("Ping", "Call"), ("Network",)),
            (("Path",), ("World",), ("Tamper",)))
    BOX, WIDTH = 54, 164           # one box, three boxes
    SMALLEST = (65, 15)            # smaller: a plain list

    def __init__(self):
        self.on, self.shown, self.run, self.plan, self.margin = False, False, {}, (), 0
        self.took = ""             # the time of the full test, for the last line
        self.begin = self.ended = None                 # the clock of the test
        self.panels = {}
        self.speeds = {}           # all speed samples, for the two graphs
        self.expected = {}
        self.status = ""           # progress, on the line where the next result comes
        self.since = 0.0           # time of the last result or change of the progress
        self.drawn = 0             # width of the results on the screen
        self.lock = threading.RLock()                  # only one thread draws at a time
        self.done, self.watcher = threading.Event(), None
        self.top, self.follow = 0, True                # first line in view; follow the current test
        self.keys, self.saved = False, None            # keys can scroll; terminal mode before the test

    def start(self, run, titles):
        """Titles: the panels that this run will fill, in any order."""
        size = shutil.get_terminal_size((80, 20))
        self.on = sys.stdout.isatty() and size.columns >= self.SMALLEST[0] and size.lines >= self.SMALLEST[1]
        self.run, self.panels = run, {}
        self.begin, self.ended = time.monotonic(), None
        self.speeds, self.expected = {"down": [], "up": []}, {"down": 1, "up": 1}
        self.plan = {title.split()[0].strip(","): title for title in titles}
        if self.on:
            second_screen(True)
            self.status, self.top, self.follow = "", 0, True
            self.since = time.monotonic()
            self.draw()
            self.done.clear()
            self.start_keys()
            self.watcher = threading.Thread(target=self.watch, args=(size,), daemon=True)
            self.watcher.start()

    def stop_clock(self):
        self.ended = self.ended or time.monotonic()

    def elapsed(self):
        return 0 if self.begin is None else (self.ended or time.monotonic()) - self.begin

    def start_keys(self):
        """Let single keys arrive without Enter. Ctrl+C still stops the test."""
        self.keys = bool(sys.stdin and sys.stdin.isatty())
        if self.keys and SYSTEM != "Windows":
            import termios
            import tty
            terminal = sys.stdin.fileno()
            self.keys = os.tcgetpgrp(terminal) == os.getpgrp()      # not when started with &
            if self.keys:
                self.saved = termios.tcgetattr(terminal)
                tty.setcbreak(terminal, termios.TCSADRAIN)

    def watch(self, size):
        """Scroll and resize while a test runs."""
        changed, drawn = None, (0, 0)   # time of the last change of size; seconds in the last drawing
        while not self.done.is_set():
            pressed = []
            if self.keys:
                try:
                    pressed = scroll_keys()
                except (EOFError, OSError):            # the terminal closed
                    self.keys = False
            else:
                self.done.wait(0.05)
            before, size = size, shutil.get_terminal_size((80, 20))
            if size != before:
                changed = time.monotonic()
            settled = changed is not None and time.monotonic() - changed > 0.2
            seconds = int(time.monotonic() - self.since), int(self.elapsed())
            if pressed:
                self.scroll(pressed)
            elif size != before or settled or seconds != drawn:    # settled: one more time
                self.draw()
            drawn = seconds
            if settled:
                changed = None

    def scroll(self, pressed):
        with self.lock:
            page = max(1, self.view()[0] - 2)
            for name in pressed:
                self.follow = name == "end"
                if name == "home":
                    self.top = 0
                else:
                    self.top += {"up": -1, "down": 1, "page up": -page, "page down": page}.get(name, 0)
                self.top = max(0, min(self.top, self.view()[1]))
            self.draw()

    def view(self):
        """Return (lines in view, highest value of top)."""
        room, height = shutil.get_terminal_size((80, 20)).lines - 1, len(self.lines())
        return (room, 0) if height <= room else (room - 1, height - room + 1)

    def stop_watching(self):
        self.done.set()
        if self.watcher:
            self.watcher.join()
            self.watcher = None
        if self.saved:
            import termios
            try:
                termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self.saved)
            except (termios.error, OSError):           # the terminal closed
                pass
            self.saved = None

    def add(self, title):
        with self.lock:
            self.panels[title.replace(",", " ").split()[0]] = [title]
            self.status, self.since = "", time.monotonic()
            self.draw()

    def write(self, text):
        with self.lock:
            self.panels[list(self.panels)[-1]].append(text)
            self.status, self.since = "", time.monotonic()       # the result replaces the progress
            self.draw()

    def progress(self, text):
        with self.lock:
            text = clip(text, self.BOX - 4)
            if text != self.status:
                self.status, self.since = text, time.monotonic()
            if text:                                   # if empty, the next result draws it
                self.draw()

    def waiting(self):
        """The progress line. It counts seconds if nothing changes, to show that the test still runs."""
        seconds = int(time.monotonic() - self.since) if self.watcher else 0
        text = self.status or (paint("Working...", GRAY) if seconds else "")
        return text + paint(f" {seconds} s", GRAY) if seconds and visible(text) < self.BOX - 10 else text

    def feed(self, key, mbps):
        """Add one speed sample. The next progress line draws the graph."""
        if self.on:
            self.speeds[key].append(mbps)

    @staticmethod
    def box(title, lines, width, height=0, corner=""):
        """A box as a list of lines. The corner is a short text in the top line."""
        inside, body = width - 4, []
        side = paint("\u2502", GRAY)
        for text in lines:
            if text == DIVIDER:
                body.append(paint("\u251c" + "\u2500" * (width - 2) + "\u2524", GRAY))
                continue
            parts = [text] if visible(text) <= inside else textwrap.wrap(text, inside, subsequent_indent="    ")
            body += [f"{side} {pad(part, inside)} {side}" for part in parts]
        body += [f"{side} {' ' * inside} {side}"] * (height - 2 - len(body))
        top = paint("\u250c\u2500", GRAY) + " " + paint(title, f"1;{ACCENT}") + " "
        dashes = "\u2500" * (width - len(title) - 5 - (len(corner) + 3 if corner else 0))
        end = f"{paint(dashes, GRAY)} {corner} " + paint("\u2500\u2510", GRAY) if corner else paint(dashes + "\u2510", GRAY)
        return ([top + end] + body
                + [paint("\u2514" + "\u2500" * (width - 2) + "\u2518", GRAY)])

    def panel(self, name, height=0, width=BOX):
        title, *lines = self.panels.get(name) or [self.plan[name]]
        current = list(self.panels)[-1] if self.panels else next(iter(self.plan))
        waiting = self.waiting() if self.on and name == current else ""
        if waiting:
            lines.append(waiting)
        return self.box(title, lines, width, height)

    def small_graph(self, key, width):
        """All speed samples in two lines."""
        values = self.speeds.get(key) or []
        step = max(len(values), self.expected.get(key, 1), width) / width
        groups = [values[int(i * step):int((i + 1) * step)] for i in range(width)]
        lines = graph([statistics.mean(g) for g in groups if g], 2, "")
        return [text.partition("|")[2] for text in lines[:2]]

    def results(self, height, width):
        def text(value):
            return "-" if value is None else f"{value:.1f}"

        down, up, ping_ms, jitter, loss = averages(self.run)
        half = (width - 5) // 2
        columns = []
        for name, key, value, color in (("Download", "down", down, DOWN), ("Upload", "up", up, UP)):
            columns.append([f"{name}, Mbps"] + [paint(t, color) for t in large(text(value))]
                           + [paint(t, color) for t in self.small_graph(key, half - 2)])
        lines = [pad(left, half) + " " + right for left, right in zip(*columns)]
        speed = self.run.get("speed") or {}

        def numbers(items):
            return "".join(pad(f"{name} {paint(text(value), BOLD)}{unit}", 15) for name, value, unit in items)

        lines += [DIVIDER,
                  "Ping       " + numbers((("average", ping_ms, ""), ("jitter", jitter, ""), ("loss", loss, " %"))),
                  "Delay, ms  " + numbers((("idle", speed.get("idle_ms"), ""), ("down", speed.get("down_ms"), ""),
                                           ("up", speed.get("up_ms"), "")))]
        return self.box("Average", lines, width, height, minutes(self.elapsed()))

    @staticmethod
    def columns():
        """Boxes side by side."""
        columns = shutil.get_terminal_size((80, 20)).columns
        return 3 if columns >= 166 else 2 if columns >= 111 else 1

    def compose(self):
        """Return (lines, width) for this window."""
        count = self.columns()
        if count < 3:
            return self.compose_narrow(count)
        frame = framed_banner(height=11)               # as high as the averages
        lines = [f"{left} {right}" for left, right in zip(frame, self.results(len(frame), self.WIDTH - CARD - 1))]
        for groups in self.ROWS:
            groups = [[n for n in group if n in self.plan] for group in groups]
            groups = [group for group in groups if group]
            if not groups:
                continue
            height = max(sum(len(self.panel(n)) for n in group) for group in groups)
            columns = []
            for group in groups:       # the last box in a column fills the space
                stack = [text for n in group[:-1] for text in self.panel(n)]
                columns.append(stack + self.panel(group[-1], height - len(stack)))
            columns += [[" " * self.BOX] * height] * (3 - len(columns))
            lines += [" ".join(parts) for parts in zip(*columns)]
        return lines, self.WIDTH

    def compose_narrow(self, count):
        """One or two columns of boxes."""
        width = 109 if count == 2 else 63
        lines = framed_banner(width) + self.results(11, width)
        stacks = [[] for _ in range(count)]
        for name in [n for groups in self.ROWS for group in groups for n in group if n in self.plan]:
            min(stacks, key=len).extend(self.panel(name, width=self.BOX if count == 2 else width))
        height = max(map(len, stacks))
        for stack in stacks:
            stack += [" " * self.BOX] * (height - len(stack))
        return lines + [" ".join(parts) for parts in zip(*stacks)], width

    def lines(self):
        lines, width = self.compose()
        columns = shutil.get_terminal_size((80, 20)).columns
        self.margin = max(1, (columns - width) // 2)
        return [" " * self.margin + clip(text, columns - self.margin - 1) for text in lines]

    def find_current(self, lines, room):
        """Keep the current test in view."""
        name = list(self.panels)[-1] if self.panels else None
        if name not in self.plan:                      # the averages have their own box
            return
        title = f" {paint(self.panels[name][0], f'1;{ACCENT}')} "
        start = next((number for number, text in enumerate(lines) if title in text), 0)
        end = start + len(self.panel(name, width=self.BOX if self.columns() > 1 else 63))
        if start < self.top or end > self.top + room:
            self.top = max(0, end - room)

    def draw(self):
        """Draw during a test."""
        with self.lock:
            lines, (room, last) = self.lines(), self.view()
            if self.follow:
                self.find_current(lines, room)
            self.top = max(0, min(self.top, last))
            shown = lines[self.top:self.top + room]
            if last:
                width = shutil.get_terminal_size((80, 20)).columns - self.margin - 1
                text = (f"{minutes(self.elapsed())}  Lines {self.top + 1}-{self.top + room} of {len(lines)}  "
                        "Arrows, PgUp/PgDn: scroll  End: current test")
                shown.append(" " * self.margin + paint(text[:width], GRAY))
            sys.stdout.write("\033[H" + "".join(text + "\033[K\n" for text in shown) + "\033[J")
            sys.stdout.flush()

    def show(self):
        """Show the results, on the normal screen if they need to scroll."""
        lines = self.lines()
        second_screen(len(lines) + 3 <= shutil.get_terminal_size((80, 20)).lines)
        clear_screen()
        self.drawn = max(map(visible, lines))
        sys.stdout.write("\n".join(lines) + "\n")
        sys.stdout.flush()

    def finish(self):
        self.stop_clock()
        self.stop_watching()
        if self.on:
            self.on, self.shown = False, True
            self.show()

    def close(self, keep):
        """Leave the results. With keep, they stay in the terminal."""
        self.stop_watching()
        if self.shown and _second_screen:
            second_screen(False)
            if keep:
                print("\n".join(self.lines()))
        second_screen(False)
        self.shown, self.margin = False, 0


BOARD = Dashboard()


def heading(text):
    if BOARD.on:
        BOARD.add(text)
    else:
        print("\n" + paint(text, f"1;{ACCENT}"))


def live(text, boxed=None):
    """Show progress on one line. Boxed: the text to use in a box."""
    if BOARD.on:
        BOARD.progress(boxed or (paint(text.strip(), GRAY) if text else ""))
    elif sys.stdout.isatty():
        width = shutil.get_terminal_size((80, 20)).columns - 1
        sys.stdout.write("\r" + text[:width].ljust(width))
        sys.stdout.flush()


def transfer_progress(label, start, upload, speed, done):
    """Start: the first columns of the result."""
    color = UP if upload else DOWN
    live(f"  {label:<31} [{'#' * int(done * 20):<20}] {speed:7.0f} Mbps",
         f"{start} {paint(f'{speed:6.1f}', color)}  {paint(bar(done, 1, 12), color)}")


def clear_live():
    live("")
    if not BOARD.on and sys.stdout.isatty():
        sys.stdout.write("\r")


def divider():
    if BOARD.on:
        BOARD.write(DIVIDER)


def line(text):
    clear_live()
    if BOARD.on:
        BOARD.write(text)
    else:
        print("  " + text)


def row(name, detail, width=26):
    line(f"{name:<{width}} {detail}")


# ---------------------------------------------------------------- verdicts
# Fixed limits, this run only: a laptop changes networks.
def verdict(level, text):
    for number, part in enumerate(textwrap.wrap(text, 48)):
        line((paint("\u25cf", VERDICTS[level]) if number == 0 else " ") + " " + part)


def ping_verdict(router, internet):
    """Router: one result or None. Internet: {name: result}."""
    losing = [name for name, result in internet.items() if result["loss"] > 0]
    if all(result["loss"] >= 100 for result in internet.values()):
        verdict("bad", "No ping reply. If the other tests work, this network just blocks ping.")
    elif not losing:
        verdict("good", "No loss.")
    elif len(losing) == 1:
        verdict("good", f"Only {losing[0]} lost packets, so it's probably that server.")
    elif router and 0 < router["loss"] < 100:
        verdict("bad", "The loss starts between you and the router.")
    else:
        verdict("bad", "The loss starts after the router.")


def load_verdict(result):
    """Delay increase on a busy connection."""
    busy = [result[key] for key in ("down_ms", "up_ms") if key in result]
    if "idle_ms" not in result or not busy:
        return
    rise = max(0.0, max(busy) - result["idle_ms"])
    if rise < 30:
        verdict("good", f"Delay only rises {rise:.0f} ms under load, which is fine.")
    elif rise < 100:
        verdict("fair", f"Delay rises {rise:.0f} ms under load. Calls and games may lag during big downloads.")
    else:
        verdict("bad", f"Delay rises {rise:.0f} ms under load. Calls and games will lag during big downloads.")


def call_verdict(results):
    """Results: {server: numbers}. The best server counts, because one can be busy."""
    if not results:
        verdict("bad", "No reply. This network may be blocking calls.")
        return

    def level(r):
        missing = r["loss_pct"] + r["late_pct"]
        if missing > 5 or r["jitter_ms"] > 60 or r["avg_ms"] > 800:
            return 2
        return int(missing > 1 or r["jitter_ms"] > 30 or r["avg_ms"] > 300)

    verdict(*(("good", "Good for voice and video calls."),
              ("fair", "Calls will work, but the sound may cut out."),
              ("bad", "Bad for calls."))[min(level(r) for r in results.values())])


# Public certificate companies.
PUBLIC_ISSUERS = ("let's encrypt", "digicert", "sectigo", "google trust", "globalsign", "amazon", "ssl.com",
                  "ssl corp", "godaddy", "entrust", "zerossl", "buypass", "certum", "microsoft", "cloudflare",
                  "identrust", "internet security research group", "comodo", "usertrust", "actalis", "harica")


def tamper_verdict(invented, same, redirected, page, issuers):
    """Same: True, False or None for each name. Issuers: {host: issuer or error}."""
    signs, missing = [], page not in ("unchanged", "CHANGED") or None in same
    if redirected:
        signs.append("This network redirects DNS meant for other servers.")
    if invented:
        signs.append("DNS gives answers for names that don't exist.")
    usable = [m for m in same if m is not None]
    if len(usable) > 1 and not any(usable):
        signs.append("Your DNS doesn't match encrypted DNS.")
    if page == "CHANGED":
        signs.append("A plain web page came back changed. It could be a sign-in page.")
    strange = []
    for issuer in issuers.values():
        if issuer == "certificate check failed":
            strange.append("a certificate that is not trusted")
        elif issuer.startswith(ERROR_MARK):
            missing = True
        elif not any(name in issuer.lower() for name in PUBLIC_ISSUERS):
            strange.append(issuer)
    if strange:
        signs.append(f"Something may be opening your encrypted traffic: {strange[0].rstrip('.')}. "
                     "Work networks and antivirus often do this.")
    for text in signs:
        verdict("bad", text)
    if not signs:
        text = "No sign of tampering."
        if False in usable:
            text += " Some DNS answers differ, but big sites do that."
        if missing:
            text += " Some checks got no reply."
        verdict("fair" if missing else "good", text)


def throttle_verdict(first, last):
    change = (last / first - 1) * 100
    if change > -20:
        verdict("good", "No sign of throttling.")
    elif change > -50:
        verdict("fair", f"The speed fell {-change:.0f} %. It could just be a busy network, so test again later.")
    else:
        verdict("bad", f"The speed fell {-change:.0f} % and stayed low. That looks like throttling, but a "
                       "busy network can do it too. Test again later.")


# ---------------------------------------------------------------- stored data
def move_old_settings():
    """Move the folder from an older name of the program."""
    old = next((folder for folder in OLD_DATA_DIRS if folder.is_dir()), None)
    if old and not DATA_DIR.exists():
        try:
            old.rename(DATA_DIR)
        except OSError as error:
            sys.exit(f"Could not move your settings from {old} to {DATA_DIR}: {error}")


def load_config():
    try:
        config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        config = {}
    except (OSError, ValueError) as error:
        sys.exit(f"Cannot read {CONFIG_FILE}: {error}")
    config.setdefault("devices", {})
    return config


def private_settings():
    """Settings from the private file, or an empty dict."""
    try:
        data = json.loads(PRIVATE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def private_homelab():
    return str(private_settings().get("homelab") or "")


def save_config(config):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")


def load_history():
    runs = []
    try:
        lines = HISTORY_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return runs
    for line in lines:
        try:                       # a power cut can leave a damaged last line
            run = json.loads(line)
        except ValueError:
            continue
        if isinstance(run, dict):
            runs.append(run)
    return runs


def save_run(run):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with HISTORY_FILE.open("a", encoding="utf-8") as file:
            file.write("\n" + json.dumps(run))
    except OSError as error:
        print(f"  Could not save this result: {error}")


# ---------------------------------------------------------------- network tools
def command(args, timeout=15):
    env = dict(os.environ, LC_ALL="C")
    try:
        done = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              stdin=subprocess.DEVNULL, timeout=timeout, env=env)
        return done.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return ""


def tcp_ms(host, port, timeout=2.0):
    """Time to open a TCP connection in ms, or None."""
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return (time.perf_counter() - start) * 1000
    except OSError:
        return None


def parse_ping(text):
    """Reply times in ms. Only real replies contain a TTL and a time."""
    times = []
    for line in text.splitlines():
        if "ttl" in line.lower():
            match = re.search(r"[=<]\s*(\d+(?:[.,]\d+)?)\s*ms", line)
            if match:
                times.append(float(match.group(1).replace(",", ".")))
    return times


class PingOptions(ctypes.Structure):
    _fields_ = [("ttl", ctypes.c_ubyte), ("tos", ctypes.c_ubyte), ("flags", ctypes.c_ubyte), ("size", ctypes.c_ubyte),
                ("data", ctypes.c_void_p)]


def windows_ping(address, count=1, ttl=128):
    """Send pings, 0.3 s apart, without a wait for the one before.
    Return a list of (status, address that answered, ms). Status 0 is a reply, 11013 is a router on the way."""
    library = ctypes.WinDLL("iphlpapi")
    library.IcmpCreateFile.restype = ctypes.c_void_p
    library.IcmpSendEcho.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint16,
                                     ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32]
    library.IcmpCloseHandle.argtypes = [ctypes.c_void_p]
    target, data = struct.unpack("=I", socket.inet_aton(address))[0], b"didymus " * 4

    def one(number):
        time.sleep(number * 0.3)
        handle = library.IcmpCreateFile()
        if handle in (None, ctypes.c_void_p(-1).value):
            raise OSError("ping is not available")
        try:
            options, reply = PingOptions(ttl=ttl), ctypes.create_string_buffer(512)
            start = time.perf_counter()
            answers = library.IcmpSendEcho(handle, target, data, len(data), ctypes.byref(options), reply, len(reply), 1000)
            took = (time.perf_counter() - start) * 1000
            if not answers:
                return None
            source, status, ms = struct.unpack_from("=4sII", reply)
            return status, socket.inet_ntoa(source), max(ms, min(took, ms + 1))        # Windows rounds down
        finally:
            library.IcmpCloseHandle(handle)

    if count == 1:
        return [found for found in [one(0)] if found]
    with ThreadPoolExecutor(max_workers=count) as pool:
        return [found for found in pool.map(one, range(count)) if found]


def ping(host, count=10):
    """Return a dict with loss (%), and min, avg, max and jitter (ms)."""
    times = None
    if SYSTEM == "Windows":
        try:
            address = socket.getaddrinfo(host, None, socket.AF_INET)[0][4][0]
            times = [ms for status, _, ms in windows_ping(address, count) if status == 0]
        except (OSError, AttributeError):
            pass                   # use the ping program
    if times is not None:
        pass
    elif shutil.which("ping"):
        if SYSTEM == "Windows":
            args = ["ping", "-n", str(count), "-w", "1000", host]
        elif SYSTEM == "Darwin":
            args = ["ping", "-n", "-c", str(count), "-i", "0.3", "-W", "1000", host]
        else:
            args = ["ping", "-n", "-c", str(count), "-i", "0.3", "-W", "1", host]
        times = parse_ping(command(args, timeout=count * 2 + 5))
    else:                          # no ping program: use TCP connections
        times = [t for t in (tcp_ms(host, 443, 1) for _ in range(count)) if t is not None]
    result = {"loss": max(0.0, 100.0 * (count - len(times)) / count)}
    if times:
        steps = [abs(a - b) for a, b in zip(times, times[1:])]
        result.update(min=min(times), avg=statistics.mean(times), max=max(times),
                      jitter=statistics.mean(steps) if steps else 0.0)
    return result


def ping_text(result):
    if "avg" not in result:
        return "no reply"
    return "{min:5.1f} {avg:5.1f} {max:5.1f} {jitter:5.1f} {loss:5.0f}".format(**result)


class Gateway(ctypes.Structure):
    pass


class Adapter(ctypes.Structure):
    """The start of IP_ADAPTER_ADDRESSES in Windows."""


Gateway._fields_ = [("length", ctypes.c_uint64), ("next", ctypes.POINTER(Gateway)),
                    ("address", ctypes.POINTER(ctypes.c_ubyte * 16)), ("size", ctypes.c_int)]
Adapter._fields_ = [
    ("length", ctypes.c_uint32), ("index", ctypes.c_uint32), ("next", ctypes.POINTER(Adapter)),
    ("lists", ctypes.c_void_p * 5), ("suffix", ctypes.c_void_p), ("description", ctypes.c_void_p),
    ("name", ctypes.c_wchar_p), ("mac", ctypes.c_ubyte * 8), ("mac_length", ctypes.c_uint32),
    ("flags", ctypes.c_uint32), ("mtu", ctypes.c_uint32), ("kind", ctypes.c_uint32), ("status", ctypes.c_uint32),
    ("index6", ctypes.c_uint32), ("zones", ctypes.c_uint32 * 16), ("prefix", ctypes.c_void_p),
    ("speed", ctypes.c_uint64), ("receive", ctypes.c_uint64), ("wins", ctypes.c_void_p),
    ("gateway", ctypes.POINTER(Gateway))]


def windows_adapter():
    """The adapter that goes to the internet. PowerShell gives the same facts, but needs seconds."""
    library, best, size = ctypes.WinDLL("iphlpapi"), ctypes.c_uint32(), ctypes.c_uint32(30000)
    if library.GetBestInterface(struct.unpack("=I", socket.inet_aton("1.1.1.1"))[0], ctypes.byref(best)):
        return {}
    for _ in range(3):             # 111: the buffer is too small, and size is now correct
        memory = ctypes.create_string_buffer(size.value)
        error = library.GetAdaptersAddresses(socket.AF_INET, 0x8E, None, memory, ctypes.byref(size))
        if error != 111:
            break
    place = ctypes.cast(memory, ctypes.POINTER(Adapter))
    while not error and place:
        found = place.contents
        if found.index == best.value:
            gateway = found.gateway and socket.inet_ntoa(bytes(found.gateway.contents.address.contents)[4:8])
            known = 0 < found.speed < 2 ** 63
            return {"gateway": gateway or None, "adapter": found.name, "mbps": found.speed // 1_000_000 if known else None,
                    "wifi": {71: True, 6: False}.get(found.kind)}
        place = found.next
    return {}


def connection_info():
    """Find the router address, network adapter and link speed."""
    info = {"gateway": None, "adapter": None, "mbps": None, "wifi": None}
    if SYSTEM == "Windows":
        info.update(windows_adapter())
    elif SYSTEM == "Darwin":
        text = command(["route", "-n", "get", "default"])
        gateway = re.search(r"gateway:\s*(\d[\d.]+)", text)
        adapter = re.search(r"interface:\s*(\S+)", text)
        info["gateway"] = gateway.group(1) if gateway else None
        if adapter:
            info["adapter"] = adapter.group(1)
            media = re.search(r"\((\d+)(G?)base", command(["ifconfig", info["adapter"]]), re.I)
            if media:
                info["mbps"] = int(media.group(1)) * (1000 if media.group(2) else 1)
                info["wifi"] = False
    else:
        try:
            rows = [r.split() for r in Path("/proc/net/route").read_text().splitlines()[1:]]
            rows = [r for r in rows if r[1] == "00000000" and r[7] == "00000000"]
            if rows:
                best = min(rows, key=lambda r: int(r[6]))
                info["adapter"] = best[0]
                gateway = socket.inet_ntoa(struct.pack("<L", int(best[2], 16)))
                info["gateway"] = None if gateway == "0.0.0.0" else gateway
        except (OSError, IndexError, ValueError):
            pass
        if info["adapter"]:
            base = Path("/sys/class/net") / info["adapter"]
            info["wifi"] = (base / "wireless").exists()
            try:
                speed = int((base / "speed").read_text())
                info["mbps"] = speed if speed > 0 else None
            except (OSError, ValueError):
                pass
    return info


def dns_system(name, timeout=5):
    """Ask the DNS server that this computer uses. Return ms or None."""
    result = []

    def work():
        start = time.perf_counter()
        try:
            socket.getaddrinfo(name, 443)
            result.append((time.perf_counter() - start) * 1000)
        except OSError:
            pass

    thread = threading.Thread(target=work, daemon=True)   # getaddrinfo has no timeout
    thread.start()
    thread.join(timeout)
    return result[0] if result else None


def dns_direct(server, name, timeout=2):
    """Ask a public DNS server directly. Return ms, or None with no answer."""
    query_id = random.randrange(65536)
    question = b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\0"
    packet = struct.pack(">6H", query_id, 0x0100, 1, 0, 0, 0) + question + b"\0\1\0\1"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        start = time.perf_counter()
        try:
            sock.sendto(packet, (server, 53))
            reply = sock.recv(2048)
        except OSError:
            return None
    delay = (time.perf_counter() - start) * 1000
    if len(reply) < 12:
        return None
    reply_id, flags, _, answers = struct.unpack(">4H", reply[:8])
    return delay if reply_id == query_id and (flags & 15) == 0 and answers > 0 else None


def first_answer(work, items):
    """Do the work for all items at the same time. Return the first result that is not empty."""
    pool = ThreadPoolExecutor(max_workers=len(items))
    try:
        for job in as_completed([pool.submit(work, item) for item in items]):
            if job.result() not in (None, {}):
                return job.result()
        return None
    finally:
        pool.shutdown(wait=False)


def clock_offset():
    """Seconds between this clock and internet time (NTP), or None."""
    return first_answer(ntp_offset, NTP_SERVERS)


def ntp_offset(server):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(2)
            sent = time.time()
            sock.sendto(b"\x23" + 47 * b"\0", (server, 123))
            reply = sock.recv(512)
            received = time.time()
    except OSError:
        return None
    seconds, fraction = struct.unpack(">II", reply[40:48]) if len(reply) >= 48 else (0, 0)
    return (sent + received) / 2 - (seconds - 2208988800 + fraction / 2 ** 32) if seconds else None


def open_url(url, method="GET", length=None, timeout=8, small_buffer=False, tries=4):
    """Open a URL and follow redirects. For POST, stop before the body."""
    for _ in range(tries):
        part = urlsplit(url)
        kind = http.client.HTTPSConnection if part.scheme == "https" else http.client.HTTPConnection
        conn = kind(part.hostname, part.port, timeout=timeout)
        try:
            conn.connect()
            if small_buffer:       # do not count data that waits in this computer
                conn.sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 512 * 1024)
            conn.putrequest(method, (part.path or "/") + (f"?{part.query}" if part.query else ""),
                            skip_accept_encoding=True)
            conn.putheader("User-Agent", USER_AGENT)
            if length is not None:
                conn.putheader("Content-Type", "application/octet-stream")
                conn.putheader("Content-Length", str(length))
            conn.endheaders()
            if method == "POST":
                return conn, None
            response = conn.getresponse()
        except BaseException:
            conn.close()
            raise
        if response.status in (301, 302, 303, 307, 308) and response.getheader("Location"):
            url = urljoin(url, response.getheader("Location"))
            conn.close()
            continue
        if response.status != 200:
            conn.close()
            raise OSError(http_problem(response.status))
        return conn, response
    raise OSError("too many redirects")


def http_problem(status):
    if status == 429:
        return "server limit reached (HTTP 429), try again later"
    if status in (401, 403):
        return f"server refused the test (HTTP {status})"
    return f"server error (HTTP {status})"


def cloudflare_trace():
    """Your public address, country and closest Cloudflare site, as a dict. Some networks block 1.1.1.1."""
    return first_answer(read_trace, TRACE_URLS) or {}


def read_trace(url):
    try:
        conn, response = open_url(url, timeout=3)
        try:
            text = response.read(4096).decode("utf-8", "replace")
        finally:
            conn.close()
        return dict(item.split("=", 1) for item in text.splitlines() if "=" in item)
    except (OSError, http.client.HTTPException):
        return {}


def public_ip():
    return cloudflare_trace().get("ip")


# ---------------------------------------------------------------- closest servers
def server_delay(url):
    """Shortest time to open a connection in ms, or None. Works if ping is blocked."""
    part = urlsplit(url)
    port = part.port or (443 if part.scheme == "https" else 80)
    try:
        address = socket.getaddrinfo(part.hostname, port, socket.AF_INET)[0][4][0]
    except OSError:
        return None
    times = [t for t in (tcp_ms(address, port, 1.5) for _ in range(3)) if t is not None]
    return min(times) if times else None


def closest(servers):
    """Return (delay, name, url) for each server that answers, closest first."""
    with ThreadPoolExecutor(max_workers=24) as pool:
        delays = list(pool.map(server_delay, [url for _, _, url in servers]))
    return sorted((d, name, url) for d, (name, _, url) in zip(delays, servers) if d is not None)


def find_servers(country):
    """Find the closest servers in this part of the world."""
    region = next((r for r, codes in COUNTRIES.items() if country in codes.split()), None)
    near = [s for s in SERVERS if s[1] in NEAR[region].split()] if region else SERVERS
    live(f"  Finding the closest of {len(near)} servers...")
    found = closest(near)
    if len(near) < len(SERVERS) and (not found or min(found)[0] > 100):   # wrong location, or a VPN
        live(f"  Finding the closest of {len(SERVERS)} servers...")
        found = closest(SERVERS)
    if not found:
        return []
    # Take the closest, then the closest of a different company if it is not much farther.
    found.sort(key=lambda f: f[0] + (SLOW_MS if f[1].endswith(SLOW_COMPANY) else 0))
    first = found.pop(0)
    company = first[1].split(", ")[1]
    other = [f for f in found if f[1].split(", ")[1] not in (company, SLOW_COMPANY) and f[0] <= first[0] + 25]
    second = (other or found or [None])[0]
    rest = [f for f in found if f != second]
    return [first] + ([second] if second else []) + rest[:3]


def speed_servers(config, search=False):
    """Return (main servers, backups, ordinary downloads). Saves the choice."""
    if private_settings().get("servers") == "fixed":
        return DOWNLOADS, BACKUPS, ORDINARY
    trace = cloudflare_trace()
    place = f"{trace.get('loc', '?')}/{trace.get('colo', '?')}"
    saved = config.get("servers") or {}
    known = {url for _, _, url in SERVERS}
    locked = config.get("lock_servers") and saved.get("found")
    usable = locked or (saved.get("place") == place and saved.get("version") == VERSION and saved.get("found")
              and time.time() - saved.get("time", 0) < 30 * 86400
              and all(item[2] in known for item in saved["found"]))
    if search or not usable:
        found = find_servers(trace.get("loc", ""))
        saved = {"place": place, "version": VERSION, "time": int(time.time()),
                 "found": [[round(d, 1), name, url] for d, name, url in found]}
        if found:
            config["servers"] = saved
            try:
                save_config(config)
            except OSError:
                pass
    found = saved["found"]
    if not found:
        return DOWNLOADS, BACKUPS, ORDINARY_WORLD
    pairs = [(name, url) for _, name, url in found]
    return pairs[:2] + [DOWNLOADS[2]], pairs[2:], ORDINARY_WORLD


def servers_test(config):
    heading("Closest servers, ms")
    if private_settings().get("servers") == "fixed":
        line("The private file locks the servers.")
        return
    speed_servers(config, search=True)
    found = (config.get("servers") or {}).get("found") or []
    row("Place", (config.get("servers") or {}).get("place", "unknown"))
    for number, (delay, name, _) in enumerate(found):
        row(name, f"{delay:7.1f}" + ("" if number < 2 else "  backup"), 28)
    if not found:
        line("No server answered.")


# ---------------------------------------------------------------- health check
def health_check(config, history):
    heading("Network")
    previous = next((r["health"] for r in reversed(history) if r.get("health")), {})
    devices = config["devices"]

    live("  Looking up your adapter and router...")
    link = connection_info()
    gateway = link["gateway"]
    # Everything starts at the same time. The results show in a fixed order.
    pool = ThreadPoolExecutor(max_workers=40)
    try:
        first = pool.submit(ping, gateway) if gateway else None
        wifi = pool.submit(wifi_info, link["adapter"]) if link["wifi"] else None
        others = [pool.submit(ping, ip) for _, ip in PING_TARGETS]
        checks = [pool.submit(check_device, target) for target in devices.values()]
        names = [pool.submit(dns_system, name) for name in DNS_NAMES]
        servers = [pool.submit(dns_direct, ip, "wikipedia.org") for _, ip in PING_TARGETS]
        clock, public, ipv6 = (pool.submit(clock_offset), pool.submit(public_ip),
                               pool.submit(tcp_ms, "2606:4700:4700::1111", 443))

        # 1. Link between this computer and the network
        result = {"adapter": link["adapter"], "link_mbps": link["mbps"]}
        kind = {True: "Wi-Fi", False: "cable", None: "type unknown"}[link["wifi"]]
        row("Adapter", f"{link['adapter']}, {kind}" if link["adapter"] else "none found")
        row("Time", f"{datetime.now():%Y-%m-%d %H:%M:%S}")
        if link["mbps"]:
            row("Link speed", f"{link['mbps']} Mbps")
        if wifi:
            live("  Reading the Wi-Fi signal...")
            for name, text in wifi.result():
                row(name, text)

        # 2. DNS changes names (github.com) into addresses
        live("  Asking DNS servers...")
        lookups = [t for t in (job.result() for job in names) if t is not None]
        direct = [job.result() for job in servers]
        divider()
        count = f"{len(lookups)} of {len(DNS_NAMES)} answered"
        row("DNS, this computer", (f"{statistics.median(lookups):.0f} ms, " if lookups else "") + count)
        for (name, ip), delay in zip(PING_TARGETS, direct):
            row(f"DNS, {name} {ip}", "no reply" if delay is None else f"{delay:.0f} ms")

        # 3. Ping the router, internet and your devices
        live("  Pinging your router and the internet...")
        answer = first.result() if first else None
        internet = [job.result() for job in others]
        device_results = [job.result() for job in checks]
        targets = ([("Router", gateway)] if gateway else []) + PING_TARGETS
        pings = ([answer] if gateway else []) + internet
        good = [p for p in internet if "avg" in p]
        internet_up = bool(good) or any(tcp_ms(ip, 443) is not None for _, ip in PING_TARGETS)
        result["internet"] = internet_up
        result["loss_pct"] = round(statistics.mean(p["loss"] for p in internet), 1)
        if good:
            result["ping_ms"] = round(statistics.mean(p["avg"] for p in good), 1)
            result["jitter_ms"] = round(statistics.mean(p["jitter"] for p in good), 1)

        # 4. Clock, public address and IPv6
        live("  Checking the clock and your public address...")
        offset = clock.result() if internet_up else None
        address = public.result() if internet_up else None
        delay = ipv6.result()
    finally:
        pool.shutdown(wait=False)      # without internet, do not wait for the clock and address
    divider()
    row("Clock offset", "no reply" if offset is None else f"{offset:+.2f} s")
    old = previous.get("public_ip")
    result["public_ip"] = address or old
    row("Public address", (address or "no reply") + (f" (last time: {old})" if old and old != address else ""))
    row("IPv6", "no reply" if delay is None else f"{delay:.1f} ms")

    # 5. Ping table
    heading("Ping, ms")
    row("", paint("  min   avg   max   jit loss%", GRAY), 20)
    for (name, ip), values in zip(targets, pings):
        row(f"{name} {ip}", ping_text(values), 20)
    for (name, target), text in zip(devices.items(), device_results):
        row(f"{name} {target}", text, 20)
    ping_verdict(answer if gateway else None,
                 {name: p for (name, _), p in zip(PING_TARGETS, internet)})
    return result


def split_target(target):
    """'host:port' -> (host, port). Port is None for a ping check."""
    host, colon, port = target.rpartition(":")
    if colon and port.isdigit() and ":" not in host:
        return host, int(port)
    return target, None


def check_device(target):
    host, port = split_target(target)
    if port:
        delay = tcp_ms(host, port, 3)
        return "no reply" if delay is None else f"{'':5} {delay:5.1f}"
    return ping_text(ping(host))


# ---------------------------------------------------------------- speed test
class Transfer:
    """Moves data on many connections and measures the steady speed."""

    def __init__(self, url, upload, streams):
        self.url, self.upload, self.streams = url, upload, streams
        self.counts = [0] * streams
        self.stop = threading.Event()
        self.error = None
        self.sockets = {}
        self.samples = []

    def _download(self, index, buffer):
        conn, response = open_url(self.url)
        self.sockets[index] = conn.sock or response
        try:
            while not self.stop.is_set():
                size = response.readinto(buffer)
                if not size:
                    return
                self.counts[index] += size
        finally:
            response.close()
            conn.close()

    def _upload(self, index, buffer):
        conn, _ = open_url(self.url, "POST", UPLOAD_CHUNK, small_buffer=True)
        self.sockets[index] = conn.sock
        try:
            left = UPLOAD_CHUNK
            while left and not self.stop.is_set():
                part = buffer[:min(left, len(buffer))]
                conn.sock.sendall(part)
                self.counts[index] += len(part)
                left -= len(part)
            if not left:
                response = conn.getresponse()
                response.read()
                if response.status >= 400:
                    raise OSError(http_problem(response.status))
        finally:
            conn.close()

    def _worker(self, index):
        # Random data, so that nothing on the path can compress it.
        buffer = memoryview(os.urandom(65536) if self.upload else bytearray(65536))
        errors = 0
        while not self.stop.is_set():
            before = self.counts[index]
            try:
                (self._upload if self.upload else self._download)(index, buffer)
                errors = 0
            except (OSError, http.client.HTTPException) as error:
                if self.stop.is_set():
                    return
                self.error = error
                errors = errors + 1 if self.counts[index] == before else 1
                if errors >= 2 or "HTTP 4" in str(error):
                    return
                self.stop.wait(0.3)

    def run(self, seconds, label, start_text=""):
        """Return (average, lowest and highest Mbps, bytes moved, delays in ms)."""
        live(f"  {label}...", f"{start_text}      -")
        workers = [threading.Thread(target=self._worker, args=(i,), daemon=True)
                   for i in range(self.streams)]
        delays = []

        def probe():
            while not self.stop.wait(0.25):
                delay = tcp_ms(*LATENCY_TARGET)
                if delay is not None:
                    delays.append(delay)

        for worker in workers:
            worker.start()
        start = time.perf_counter()
        while not sum(self.counts):           # wait for the first data
            if not any(w.is_alive() for w in workers) or time.perf_counter() - start > 12:
                self._finish()
                raise OSError(str(self.error or "no data received"))
            time.sleep(0.02)
        start = time.perf_counter()
        prober = threading.Thread(target=probe, daemon=True)
        prober.start()
        mark = None
        samples = self.samples = [(start, sum(self.counts))]
        try:
            while True:
                time.sleep(0.2)
                now, total = time.perf_counter(), sum(self.counts)
                samples.append((now, total))
                if mark is None and now - start >= WARMUP:
                    mark = (now, total)
                old = samples[max(0, len(samples) - 6)]
                speed = (total - old[1]) * 8 / (now - old[0]) / 1e6
                done = min(1.0, (now - start) / (WARMUP + seconds))
                BOARD.feed("up" if self.upload else "down", speed)
                transfer_progress(label, start_text, self.upload, speed, done)
                if done >= 1:
                    break
                if not any(w.is_alive() for w in workers):
                    raise OSError(str(self.error or "the server closed the connection"))
        finally:
            self._finish()
            clear_live()
        if mark is None or total == mark[1]:
            raise OSError(str(self.error or "the transfer stopped"))
        steady = [x for x in samples if x[0] >= mark[0]]
        rates = [(b[1] - a[1]) * 8 / (b[0] - a[0]) / 1e6 for a, b in zip(steady, steady[5:])]
        average = (total - mark[1]) * 8 / (now - mark[0]) / 1e6   # rates: 1 s windows
        return average, min(rates, default=average), max(rates, default=average), total, delays

    def _finish(self):
        self.stop.set()
        for sock in list(self.sockets.values()):   # wake threads that wait for data
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except (OSError, AttributeError):
                pass


def explain(error):
    text = str(error)
    if "CERTIFICATE_VERIFY_FAILED" in text:
        return "certificate check failed"
    if isinstance(error, socket.gaierror) or "getaddrinfo" in text or "Name or service" in text:
        return "server name not found"
    return text or type(error).__name__


def speed_test(args, adapter, config):
    heading("Speed, Mbps")
    seconds = 4 if args.quick else args.seconds
    ordinary, reserve = [], []
    homelab = config.get("homelab", private_homelab())
    downloads = [(urlsplit(u).hostname or u, u) for u in args.url]
    if not downloads:
        main_servers, reserve, usual = speed_servers(config)
        ordinary = [(f"Ordinary, {name}", url) for name, url in random.sample(usual, len(usual))]
        downloads = main_servers + ordinary[:1] + ([("Homelab", homelab)] if homelab else [])
    spare_ordinary = ordinary[1:]
    backups = list(reserve)
    result = {"adapter": adapter, "down": {}, "up": {}}
    BOARD.run["speed"] = result    # the dashboard shows the average during the test
    idle = [t for t in (tcp_ms(*LATENCY_TARGET) for _ in range(8)) if t is not None]
    loaded, used = {"down": [], "up": []}, 0

    for key, word, servers in (("down", "Download", downloads), ("up", "Upload", UPLOADS)):
        queue = list(servers)
        BOARD.expected[key] = len(queue) * (WARMUP + seconds) * 5
        color = DOWN if key == "down" else UP
        if key == "up":
            divider()
        line(paint(f"{word:<25}", color) + (paint("ping    avg   low  high", GRAY) if key == "down" else ""))
        while queue:
            name, url = queue.pop(0)
            delay = server_delay(url)
            delay = "-" if delay is None else f"{delay:.0f}"
            transfer = Transfer(url, key == "up", args.streams)
            try:
                mbps, low, high, moved, delays = transfer.run(seconds, f"{word}: {name}", f"{name[:24]:<24} {delay:>4}")
            except (OSError, ValueError) as error:
                used += sum(transfer.counts)
                row(name[:24], f"no result: {explain(error)}", 24)
                spare = [] if key == "up" or name == "Homelab" else backups
                if name.startswith("Ordinary"):
                    spare = spare_ordinary
                if spare:
                    queue.insert(0, spare.pop(0))
                continue
            used += moved
            loaded[key].extend(delays)
            result[key][name] = round(mbps, 1)
            row(name[:24], f"{delay:>4} " + paint(f"{mbps:6.1f}", color) + f" {low:5.0f} {high:5.0f}", 24)
            if args.quick:
                break              # one server that works is sufficient

    divider()
    row("Data used", f"{used / 1e9:.2f} GB", 24)
    if BOARD.on:                   # the delay numbers are in the box beside the logo
        for key, delays in (("idle_ms", idle), ("down_ms", loaded["down"]), ("up_ms", loaded["up"])):
            if delays:
                result[key] = round(statistics.median(delays), 1)
        load_verdict(result)
        return result
    heading("Delay to 1.1.1.1, ms (median)")
    for name, key, delays in (("Idle", "idle_ms", idle),
                              ("During download", "down_ms", loaded["down"]),
                              ("During upload", "up_ms", loaded["up"])):
        if delays:
            result[key] = round(statistics.median(delays), 1)
        row(name, f"{result[key]:7.1f}" if delays else "no result")
    load_verdict(result)
    return result


# ---------------------------------------------------------------- more network tools
def dns_query(name, kind="A", server="1.1.1.1", timeout=2):
    """Ask one DNS server. Return a list of answers, or None with no reply."""
    number = {"A": 1, "TXT": 16}[kind]
    query_id = random.randrange(65536)
    question = b"".join(bytes([len(p)]) + p.encode() for p in name.strip(".").split(".")) + b"\0"
    question += struct.pack(">2H", number, 1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        try:
            sock.sendto(struct.pack(">6H", query_id, 0x0100, 1, 0, 0, 0) + question, (server, 53))
            reply = sock.recv(4096)
        except OSError:
            return None
    try:
        reply_id, _, _, count = struct.unpack(">4H", reply[:8])
        if reply_id != query_id:
            return None
        place, answers = 12 + len(question), []
        for _ in range(count):
            while reply[place] and reply[place] < 192:      # skip the name
                place += reply[place] + 1
            place += 2 if reply[place] >= 192 else 1
            found, _, _, size = struct.unpack(">2HIH", reply[place:place + 10])
            data = reply[place + 10:place + 10 + size]
            place += 10 + size
            if found == number == 1:
                answers.append(socket.inet_ntoa(data))
            elif found == number:
                text, i = b"", 0
                while i < len(data):
                    text += data[i + 1:i + 1 + data[i]]
                    i += 1 + data[i]
                answers.append(text.decode("utf-8", "replace"))
        return answers
    except (IndexError, struct.error, OSError):
        return None


def dns_encrypted(name, kind="A"):
    """DNS over HTTPS, which the network cannot change."""
    try:
        conn, response = open_url(f"https://8.8.8.8/resolve?name={name}&type={kind}", timeout=5)
        try:
            data = json.loads(response.read(65536).decode("utf-8", "replace"))
        finally:
            conn.close()
        number = {"A": 1, "TXT": 16}[kind]
        return [a["data"].strip('"') for a in data.get("Answer", []) if a.get("type") == number]
    except (OSError, ValueError, KeyError, http.client.HTTPException):
        return None


_owners = {}


def network_number(address):
    """Network (AS) number of an address, or None."""
    name = ".".join(reversed(address.split("."))) + ".origin.asn.cymru.com"
    answer = dns_query(name, "TXT") or dns_encrypted(name, "TXT")
    return answer[0].split("|")[0].split()[0] if answer and answer[0].strip() else None


def owner(address):
    """The company that owns an address."""
    if address not in _owners:
        ip = ipaddress.ip_address(address)
        if ip in ipaddress.ip_network("100.64.0.0/10"):
            _owners[address] = "ISP internal"
        elif ip.is_private:
            _owners[address] = "private network"
        else:
            number = network_number(address)
            answer = number and (dns_query(f"AS{number}.asn.cymru.com", "TXT")
                                 or dns_encrypted(f"AS{number}.asn.cymru.com", "TXT"))
            text = answer[0].split("|")[-1].strip() if answer else "unknown"
            text = re.sub(r",\s*[A-Z]{2}$", "", text)
            _owners[address] = text.split(" - ", 1)[-1]
    return _owners[address]


def wifi_info(adapter):
    """Return Wi-Fi facts as (name, text) pairs. Empty if the system gives none."""
    found = []
    if SYSTEM == "Windows":
        values = {}
        for line in command(["netsh", "wlan", "show", "interfaces"]).splitlines():
            key, colon, value = line.partition(":")
            if colon:
                values.setdefault(key.strip().lower(), value.strip())
        if values.get("signal"):
            power = values.get("rssi")
            found.append(("Wi-Fi signal", values["signal"] + (f", {power} dBm" if power else "")))
        parts = [values.get("channel"), values.get("band"), values.get("radio type")]
        if parts[0]:
            found.append(("Wi-Fi channel", ", ".join(p for p in parts if p)))
    elif SYSTEM == "Linux" and adapter:
        try:
            for line in Path("/proc/net/wireless").read_text().splitlines():
                if line.strip().startswith(adapter + ":"):
                    found.append(("Wi-Fi signal", f"{float(line.split()[3]):.0f} dBm"))
        except (OSError, ValueError, IndexError):
            pass
        match = re.search(r"channel (\d+) \((\d+) MHz\)", command(["iw", "dev", adapter, "info"]))
        if match:
            megahertz = int(match.group(2))
            band = "2.4 GHz" if megahertz < 3000 else "5 GHz" if megahertz < 5925 else "6 GHz"
            found.append(("Wi-Fi channel", f"{match.group(1)}, {band}"))
    return found


# ---------------------------------------------------------------- path
def parse_hop(text, target):
    """The router that answered a ping with a short life."""
    if parse_ping(text):
        return target
    for line in text.splitlines():
        if "nreachable" in line:
            continue
        for address in re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", line):
            if address != target:
                return address
    return None


def find_hop(target, stop):
    if SYSTEM == "Windows":
        try:
            for _ in range(2):
                for status, address, _ in windows_ping(target, ttl=stop):
                    if status in (0, 11013):
                        return address
            return None
        except (OSError, AttributeError):
            pass                   # use the ping program
    flags = {"Windows": ["-n", "1", "-w", "1000", "-i"],
             "Darwin": ["-n", "-c", "1", "-W", "1000", "-m"]}.get(
                 SYSTEM, ["-n", "-c", "1", "-W", "1", "-t"])
    for _ in range(2):
        address = parse_hop(command(["ping"] + flags + [str(stop), target], 6), target)
        if address:
            return address
    return None


def host_name(text):
    """The name in a pasted web address, or the text as it is."""
    try:
        return urlsplit(text if "//" in text else "//" + text).hostname or text
    except ValueError:
        return text


def get_facts(url):
    """The JSON answer of a web address, or an empty dict."""
    try:
        conn, response = open_url(url, timeout=3)
        try:
            data = json.loads(response.read(20000).decode("utf-8", "replace"))
        finally:
            conn.close()
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, http.client.HTTPException):
        return {}


def position(facts):
    try:
        latitude, longitude = map(float, facts["loc"].split(","))
        return latitude, longitude
    except (KeyError, ValueError, AttributeError):
        return None


def too_far(here, there, ms):
    """Light in a cable goes 100 km and back in 1 ms. 150 km more, because places are not exact."""
    if not here or not there or ms is None:
        return False
    a, b, c, d = map(math.radians, here + there)
    part = math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2
    return 12742 * math.asin(math.sqrt(min(1.0, part))) > ms * 100 + 150


def find_place(address):
    """Return (city, position). Two services must agree on the country, because one is often wrong."""
    if not ipaddress.ip_address(address).is_global:
        return "", None
    facts = get_facts(f"https://ipinfo.io/{address}/json")
    if facts.get("anycast"):
        return "many places", None
    other = get_facts(f"https://ipwho.is/{address}").get("country_code")
    country, city = facts.get("country"), facts.get("city")
    if not city or other not in (None, country):
        return "", None
    return f"{city}, {facts.get('region') if country == 'US' else country}", position(facts)


def follow_path(host, stops=24, places=False):
    """Return (problem, routers in order, their delays, their owners, their places, if the last one is the host)."""
    try:
        target = socket.getaddrinfo(host, None, socket.AF_INET)[0][4][0]
    except OSError:
        return "server name not found", [], {}, {}, {}, False
    if SYSTEM != "Windows" and not shutil.which("ping"):
        return "no ping program on this computer", [], {}, {}, {}, False

    def shortest(address):
        """Some routers never answer a ping, so stop after 2."""
        delays = [ping(address, 2).get("min")]
        if delays[0] is not None:
            delays.append(ping(address, 3).get("min", delays[0]))
        return min(delays) if None not in delays else None

    with ThreadPoolExecutor(max_workers=2 * stops) as pool:
        hops = list(pool.map(lambda stop: find_hop(target, stop), range(1, stops + 1)))
        if target in hops:
            hops = hops[:hops.index(target) + 1]
        while hops and hops[-1] is None:
            hops.pop()
        real = [h for h in dict.fromkeys(hops) if h]
        times, names = pool.map(shortest, real), pool.map(owner, real)
        here = pool.submit(get_facts, "https://ipinfo.io/json") if places else None
        found = dict(zip(real, pool.map(find_place, real))) if places else {}
        times = dict(zip(real, times))
        cities = {h: "" if too_far(position(here.result()), spot, times[h]) else city
                  for h, (city, spot) in found.items()}
        return "", hops, times, dict(zip(real, names)), cities, target in hops


def path_test(host, job=None):
    """Job: the same work, already started. The boxes have no space for the places."""
    host = host_name(host)
    heading(f"Path to {host}, ms")
    live("  Following the path...")
    problem, hops, times, names, cities, arrived = job.result() if job else follow_path(host, places=True)
    if problem:
        row("Path", problem)
        return
    if not hops:
        row("Path", "no router answered")
    if any(cities.values()):
        line(paint(f"{'':<5} {'':<15} {'ms':>6}  {'near':<26} owner", GRAY))
    silent = 0
    for stop, address in enumerate(hops, 1):
        if address is None:
            silent += 1
            if stop < len(hops) and hops[stop] is None:
                continue
            first = stop - silent + 1
            line(f"{first if silent == 1 else f'{first}-{stop}':<5} no reply")
            silent = 0
            continue
        delay = times[address]
        text = "-" if delay is None else f"{delay:.1f}"
        line(f"{stop:<5} {address:<15} {text:>6}  " + (f"{cities[address][:25]:<26} " if any(cities.values()) else "")
             + paint(names[address][:20].rstrip(" ,"), GRAY))
    if hops and not arrived:
        divider()
        line("The address itself didn't answer, so the path stops here.")


# ---------------------------------------------------------------- world
def ping_world():
    """Return (min, average, loss) for each city."""
    def measure(item):
        _, host, port = item
        if port is None:
            result = ping(host, 6)
            return result.get("min"), result.get("avg"), result["loss"]
        try:
            address = socket.getaddrinfo(host, port, socket.AF_INET)[0][4][0]
        except OSError:
            return None, None, 100.0
        times = []
        for number in range(6):
            if number == 2 and not times:
                return None, None, 100.0           # blocked, so do not wait for the others
            delay = tcp_ms(address, port, 2)
            times += [] if delay is None else [delay]
        return min(times), statistics.mean(times), 100.0 * (6 - len(times)) / 6

    with ThreadPoolExecutor(max_workers=len(WORLD)) as pool:
        return list(pool.map(measure, WORLD))


def world_test(job=None):
    heading("World, ms")
    live("  Pinging the world...")
    results = job.result() if job else ping_world()
    top = max([r[1] for r in results if r[1] is not None] + [1.0])
    row("", paint("   min    avg loss%", GRAY), 18)
    for (name, _, _), (low, average, loss) in zip(WORLD, results):
        row(name, "no reply" if low is None else f"{low:6.1f} {average:6.1f} {loss:5.0f}  "
            + paint(bar(average, top, 10), ACCENT), 18)
    return {name: round(r[1], 1) for (name, _, _), r in zip(WORLD, results) if r[1] is not None}


# ---------------------------------------------------------------- tamper check
def certificate_issuer(host):
    try:
        with socket.create_connection((host, 443), timeout=5) as plain:
            with ssl.create_default_context().wrap_socket(plain, server_hostname=host) as sock:
                parts = dict(pair for group in sock.getpeercert()["issuer"] for pair in group)
        return parts.get("organizationName") or parts.get("commonName") or "unknown"
    except (OSError, KeyError, ValueError) as error:
        text = explain(error)
        return text if text == "certificate check failed" else ERROR_MARK + text


def look_for_tampering():
    invented = ["".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=18)) + ".com" for _ in range(3)]

    def system_answers(name):
        try:
            return {a[4][0] for a in socket.getaddrinfo(name, 443, socket.AF_INET)}
        except OSError:
            return set()

    def same(name):
        """Compare your DNS with encrypted DNS, by address, then by owner."""
        mine, trusted = system_answers(name), set(dns_encrypted(name) or [])
        if not mine or not trusted:
            return None
        if mine & trusted:
            return True
        return bool({network_number(a) for a in mine} & {network_number(a) for a in trusted} - {None})

    def web_page():
        try:
            conn, response = open_url("http://detectportal.firefox.com/success.txt", timeout=5)
            try:
                return "unchanged" if response.read(1000).strip() == b"success" else "CHANGED"
            finally:
                conn.close()
        except (OSError, http.client.HTTPException) as error:
            return explain(error)

    with ThreadPoolExecutor(max_workers=12) as pool:
        fake = [pool.submit(system_answers, name) for name in invented]
        match = [pool.submit(same, name) for name in DNS_NAMES]
        # 192.0.2.1 is reserved and has no server. An answer means a DNS redirect.
        redirect = pool.submit(dns_query, "wikipedia.org", "A", "192.0.2.1")
        page = pool.submit(web_page)
        issuers = [(host, pool.submit(certificate_issuer, host)) for host in DNS_NAMES]
        return (sum(bool(f.result()) for f in fake), [m.result() for m in match], redirect.result() is not None,
                page.result(), {host: issuer.result() for host, issuer in issuers})


def tamper_test(job=None):
    heading("Tamper check")
    live("  Looking for changed traffic...")
    answered, checked, redirected, page, issuers = job.result() if job else look_for_tampering()
    row("Fake names answered", f"{answered} of 3 (normal: 0)")
    usable = [m for m in checked if m is not None]
    row("DNS matches encrypted", f"{sum(usable)} of {len(usable)}" if usable else "no reply")
    row("DNS redirected", "YES" if redirected else "no")
    row("Plain web page", page)
    divider()
    for host, issuer in issuers.items():
        row(f"Cert, {host}", issuer)
    divider()
    tamper_verdict(answered, checked, redirected, page, issuers)


# ---------------------------------------------------------------- call test
def call_test(seconds=10, rate=50):
    """Send packets like a voice call to public STUN servers."""
    heading("Call test, ms")
    servers = []
    for name, host, port in CALL_SERVERS:
        try:
            servers.append((name, socket.getaddrinfo(host, port, socket.AF_INET)[0][4]))
        except OSError:
            row(name, "server name not found")
    if not servers:
        return None
    padding = struct.pack(">2H", 0x8022, 140) + b"didymus".ljust(140, b".")
    key = os.urandom(8)
    sent, received = {}, {}
    total = seconds * rate
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setblocking(False)
        start = time.perf_counter()
        number = 0
        while True:
            now = time.perf_counter()
            due = start + number / rate
            if number < total and now >= due:
                packet = struct.pack(">2HI", 1, len(padding), 0x2112A442) + key + struct.pack(">I", number)
                try:
                    sock.sendto(packet + padding, servers[number % len(servers)][1])
                except OSError:
                    pass
                sent[number] = time.perf_counter()
                number += 1
                if number % rate == 0:
                    live(f"  Call test: {number // rate} of {seconds} s")
                continue
            if number >= total and (len(received) == total or now > start + seconds + 1.5):
                break
            ready, _, _ = select.select([sock], [], [], min(0.1, max(0.0, due - now)) if number < total else 0.1)
            if ready:
                try:
                    reply = sock.recv(2048)
                except OSError:            # Windows reports a refused packet here
                    continue
                if len(reply) >= 20 and reply[8:16] == key:
                    index = struct.unpack(">I", reply[16:20])[0]
                    if index in sent:
                        received.setdefault(index, (time.perf_counter() - sent[index]) * 1000)
    clear_live()
    row("", paint("   avg    max jitter  loss%  late%", GRAY), 14)
    result = {}
    for place, (name, _) in enumerate(servers):
        mine = [i for i in sent if i % len(servers) == place]
        times = [received[i] for i in mine if i in received]
        if not times:
            row(name, "no reply", 14)
            continue
        jitter = statistics.mean([abs(a - b) for a, b in zip(times, times[1:])] or [0])
        loss = 100.0 * (len(mine) - len(times)) / len(mine)
        late = 100.0 * sum(t > CALL_LATE for t in times) / len(mine)
        row(name, f"{statistics.mean(times):6.1f} {max(times):6.1f} {jitter:6.1f} {loss:6.1f} {late:6.1f}", 14)
        result[name] = {"avg_ms": round(statistics.mean(times), 1), "jitter_ms": round(jitter, 1),
                        "loss_pct": round(loss, 1), "late_pct": round(late, 1)}
    call_verdict(result)
    return result


# ---------------------------------------------------------------- graphs
def graph(values, height, unit):
    """Draw values as columns. None shows as x on the bottom line."""
    blocks = " \u2581\u2582\u2583\u2584\u2585\u2586\u2587\u2588"
    top = max([v for v in values if v is not None] + [1.0]) * 1.05
    lines = []
    for level in range(height - 1, -1, -1):
        cells = ""
        for value in values:
            if value is None:
                cells += "x" if level == 0 else " "
                continue
            eighths = round(value / top * height * 8) - level * 8
            if level == 0:
                eighths = max(1, eighths)
            cells += blocks[max(0, min(8, eighths))]
        label = f"{top * (level + 1) / height:7.0f}" if level in (height - 1, height // 2 - 1) else " " * 7
        lines.append(f"{label} |{cells}")
    lines.append(f"{unit:>7} +" + "-" * len(values))
    return lines


# ---------------------------------------------------------------- throttle hunter
def throttle_test(args, config, seconds):
    if args.url:
        name, url = urlsplit(args.url[0]).hostname, args.url[0]
    else:
        (name, url), usual = speed_servers(config)[0][0], speed_servers(config)[2]
    heading(f"Throttle hunter, {seconds} s, {name}")

    def test(address, length, label, streams):
        transfer = Transfer(address, False, streams)
        try:
            return transfer.run(length, label)[0], transfer
        except (OSError, ValueError) as error:
            row(label, f"no result: {explain(error)}", 30)
            return None, transfer

    _, main_run = test(url, seconds, "Long download", args.streams)
    used = sum(main_run.counts)
    samples = main_run.samples
    if len(samples) > 20:
        start, end = samples[0][0], samples[-1][0]
        columns = max(30, min(150, shutil.get_terminal_size((80, 20)).columns - 14))

        def speed(a, b):
            """Average Mbps between two times, from the byte counts."""
            def at(moment):
                for (t0, n0), (t1, n1) in zip(samples, samples[1:]):
                    if t1 >= moment:
                        return n0 + (n1 - n0) * (moment - t0) / (t1 - t0)
                return samples[-1][1]
            return (at(b) - at(a)) * 8 / (b - a) / 1e6

        step = (end - start) / columns
        for text in graph([speed(start + i * step, start + (i + 1) * step) for i in range(columns)],
                          12, "Mbps"):
            line(tint(text))
        line(f"{'':9}0 s" + f"{end - start:.0f} s".rjust(columns - 3))
        line("")
        part = min(10.0, (end - start) / 3)
        first, last = speed(start + 1, start + 1 + part), speed(end - part, end)
        row(f"First {part:.0f} s", f"{first:7.1f} Mbps", 30)
        row(f"Last {part:.0f} s", f"{last:7.1f} Mbps", 30)
        row("Change", f"{(last / first - 1) * 100:+7.1f} %" if first else "-", 30)
        if first:
            throttle_verdict(first, last)
    six, second = test(url, SECONDS, f"{args.streams} connections", args.streams)
    one, third = test(url, SECONDS, "1 connection", 1)
    runs = [second, third]
    for label, value in ((f"{args.streams} connections", six), ("1 connection", one)):
        if value is not None:
            row(label, f"{value:7.1f} Mbps", 30)
    if not args.url:
        source, address = random.choice(usual)
        value, fourth = test(address, SECONDS, f"Ordinary, {source}", args.streams)
        runs.append(fourth)
        if value is not None:
            row(f"Ordinary, {source}", f"{value:7.1f} Mbps", 30)
    used += sum(sum(r.counts) for r in runs)
    print(f"\n  Data used: {used / 1e9:.2f} GB")


# ---------------------------------------------------------------- live mode
class Keys:
    """Read keys without waiting."""

    def __enter__(self):
        self.saved = None
        self.usable = bool(sys.stdin and sys.stdin.isatty())
        if self.usable and SYSTEM != "Windows":
            import termios
            import tty
            self.saved = termios.tcgetattr(sys.stdin.fileno())
            tty.setcbreak(sys.stdin.fileno())
        return self

    def __exit__(self, *_):
        if self.saved is not None:
            import termios
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self.saved)

    def pressed(self):
        if not self.usable:
            return ""
        if SYSTEM == "Windows":
            import msvcrt
            return msvcrt.getwch().lower() if msvcrt.kbhit() else ""
        if select.select([sys.stdin], [], [], 0)[0]:
            return os.read(sys.stdin.fileno(), 16).decode("utf-8", "replace").lower()
        return ""


def length_text(seconds):
    seconds = int(round(seconds))
    hours, rest = divmod(seconds, 3600)
    return (f"{hours} h " if hours else "") + (f"{rest // 60} min " if rest >= 60 else "") + f"{rest % 60} s"


def live_mode(limit=None):
    """Ping each second, draw a graph, and write each drop with its time."""
    gateway = connection_info()["gateway"]
    hosts = ["1.1.1.1", "8.8.8.8"] + ([gateway] if gateway else [])
    screen = sys.stdout.isatty()
    can_ping = any("avg" in ping(h, 1) for h in hosts[:2])

    def one(host):
        if host != gateway and not can_ping:
            return tcp_ms(host, 443, 1)
        return ping(host, 1).get("avg")

    heading("Live")
    print("  X = stop")
    print(f"  Drops are also saved in {DROPS_FILE}\n")
    values, routers = [], []
    drops, down, drawn = [], None, 0
    begin = last = time.time()

    def erase():
        nonlocal drawn
        if drawn:
            sys.stdout.write(f"\033[{drawn}A\r\033[J")
            drawn = 0

    def note(end):
        since, router = down
        seconds = max(1.0, end - since)
        drops.append(seconds)
        text = (f"{datetime.fromtimestamp(since):%Y-%m-%d %H:%M:%S}  {length_text(seconds):<14} "
                + ("router and internet" if router else "internet"))
        erase()
        print("  Drop: " + text)
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            with DROPS_FILE.open("a", encoding="utf-8") as file:
                file.write(text + "\n")
        except OSError:
            pass

    with ThreadPoolExecutor(max_workers=3) as pool, Keys() as keys:
        try:
            while keys.pressed() != "x" and (limit is None or len(values) < limit):
                now = time.time()
                if now - last > 10:            # the computer was asleep
                    if down:
                        note(last)
                        down = None
                    erase()
                    print(f"  Paused: {datetime.fromtimestamp(last):%H:%M:%S} "
                          f"to {datetime.fromtimestamp(now):%H:%M:%S}")
                last = now
                answers = list(pool.map(one, hosts))
                good = [a for a in answers[:2] if a is not None]
                values.append(min(good) if good else None)
                if gateway:
                    routers.append(answers[2])
                router_lost = any(r is not None for r in routers) and routers[-1] is None
                if values[-1] is None:
                    down = (down[0], down[1] or router_lost) if down else (now, router_lost)
                elif down:
                    note(now)
                    down = None
                if screen:
                    size = shutil.get_terminal_size((80, 24))
                    width = max(20, size.columns - 14)
                    height = max(4, min(20, size.lines - 16))
                    text = graph(values[-width:], height, "ms")
                    text += ["", f"{'':10}{'now':>8} {'avg':>8} {'max':>8} {'loss %':>8}"]
                    for name, data in (("Internet", values), ("Router", routers)):
                        real = [v for v in data if v is not None]
                        if real:
                            shown = "-" if data[-1] is None else f"{data[-1]:.1f}"
                            text.append(f"{name:<10}{shown:>8} {statistics.mean(real):8.1f} {max(real):8.1f} "
                                        f"{100 * (len(data) - len(real)) / len(data):8.1f}")
                    text += ["", f"Time {length_text(now - begin)}   Drops {len(drops) + bool(down)}"
                                 + ("   DOWN NOW" if down else "")]
                    erase()
                    print("\n".join("  " + tint(t[:size.columns - 3]) for t in text), flush=True)
                    drawn = len(text)
                values, routers = values[-86400:], routers[-86400:]
                time.sleep(max(0.0, 1 - (time.time() - now)))
        except KeyboardInterrupt:
            pass
    if down:
        note(time.time())
    print(f"\n  Drops: {len(drops)}   Total time down: {length_text(sum(drops))}")


# ---------------------------------------------------------------- history
def averages(run):
    """Averages for one run: down, up, ping, jitter, loss. None = not measured."""
    speed, health = run.get("speed") or {}, run.get("health") or {}
    values = []
    for key in ("down", "up"):     # only the speed test servers are in the average
        speeds = [v for name, v in list((speed.get(key) or {}).items())
                  if name != "Homelab" and not name.startswith("Ordinary")]
        values.append(statistics.mean(speeds) if speeds else None)
    return values + [health.get(k) for k in ("ping_ms", "jitter_ms", "loss_pct")]


def cells(values):
    return " ".join(f"{'-':>9}" if v is None else f"{v:9.1f}" for v in values)


def show_average(run):
    heading("Average")
    line(" ".join(f"{name:>9}" for name in ("Down", "Up", "Ping", "Jitter", "Loss")))
    line(" ".join(f"{unit:>9}" for unit in ("Mbps", "Mbps", "ms", "ms", "%")))
    line(cells(averages(run)))


def show_history(runs):
    if not runs:
        print("No results yet.")
        return
    names = ("Down", "Up", "Ping", "Jitter", "Loss %", "Ordinary", "Homelab")
    print(f"{'Date':<17} " + " ".join(f"{name:>9}" for name in names))
    for run in runs[-30:]:
        down = (run.get("speed") or {}).get("down") or {}
        ordinary = next((v for name, v in down.items() if name.startswith("Ordinary")), None)
        print(f"{run.get('time', '?')[:16].replace('T', ' '):<17} "
              + cells(averages(run) + [ordinary, down.get("Homelab")]))
    print("Averages. Down, Up, Ordinary and Homelab: Mbps. Ping and Jitter: ms.")


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return value


def main(again=False, arguments=None):
    global COLOR
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--full", action="store_true", help="all tests, without the menu")
    mode.add_argument("--health", action="store_true", help="health check only")
    mode.add_argument("--speed", action="store_true", help="speed test only")
    mode.add_argument("--quick", action="store_true", help="health check and one short speed test")
    mode.add_argument("--history", action="store_true", help="show past results")
    mode.add_argument("--live", action="store_true", help="ping graph that records each drop")
    mode.add_argument("--throttle", action="store_true", help="long download graph; uses a lot of data")
    mode.add_argument("--path", nargs="?", const="1.1.1.1", metavar="HOST", help="each stop on the way")
    mode.add_argument("--world", action="store_true", help="ping cities around the world")
    mode.add_argument("--tamper", action="store_true", help="does this network change your traffic?")
    mode.add_argument("--call", action="store_true", help="voice call test")
    mode.add_argument("--settings", action="store_true", help="change the settings")
    mode.add_argument("--servers", action="store_true", help="find the closest speed test servers again")
    mode.add_argument("--update", action="store_true", help="check for a new version")
    mode.add_argument("--add", nargs=2, metavar=("NAME", "ADDRESS"), help="add a device to check")
    mode.add_argument("--remove", metavar="NAME", help="remove a device")
    mode.add_argument("--homelab", metavar="URL", help="change the homelab test file, or 'off'")
    parser.add_argument("--url", action="append", default=[],
                        help="download this file for the test instead (can repeat)")
    parser.add_argument("--streams", type=positive, help="connections (default 6)")
    parser.add_argument("--seconds", type=positive, help="time for each test (default 8)")
    parser.add_argument("--version", action="version", version=f"DIDYMUS v{VERSION}")
    parser.add_argument("--no-wait", action="store_true", help="do not wait for a key at the end")
    args = parser.parse_args(arguments)
    if any(urlsplit(u).scheme not in ("http", "https") for u in args.url):
        parser.error("--url must start with http:// or https://")

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    windows_colors()

    BOARD.took = ""
    config = load_config()
    long_test = args.seconds or 60
    args.seconds = args.seconds or config.get("seconds", SECONDS)
    args.streams = args.streams or config.get("streams", STREAMS)
    if args.settings:
        if interactive():
            settings()
            return 0
        parser.error("--settings needs a terminal window")
    if args.add:
        config["devices"][args.add[0]] = args.add[1]
        save_config(config)
        print(f"Added {args.add[0]} ({args.add[1]}).")
        return 0
    if args.remove:
        if config["devices"].pop(args.remove, None) is None:
            print(f"No device has the name {args.remove}.")
            return 1
        save_config(config)
        print(f"Removed {args.remove}.")
        return 0
    if args.homelab:
        if args.homelab.lower() == "off":
            config["homelab"] = ""
            print("Removed the homelab address.")
        elif web_address(args.homelab):
            config["homelab"] = args.homelab
            print("Saved. Each speed test now includes your homelab.")
        else:
            parser.error("--homelab must be a full http:// or https:// address, or 'off'")
        save_config(config)
        return 0
    if args.update:
        print(check_update())
        return 0
    history = load_history()
    if args.history:
        if again:
            clear_screen()
            banner()
        show_history(history)
        return 0

    single = {"path": lambda: path_test(args.path), "world": world_test, "tamper": tamper_test,
              "call": call_test, "live": live_mode, "throttle": lambda: throttle_test(args, config, long_test),
              "servers": lambda: servers_test(config)}
    for name, test in single.items():
        if getattr(args, name):
            if again:
                clear_screen()
            banner()
            test()
            return 0

    run = {"time": datetime.now().isoformat(timespec="seconds")}
    panels = [] if args.speed else ["Network", "Ping, ms"]
    if not (args.health or args.speed or args.quick or args.url):
        panels += ["Path to 1.1.1.1, ms", "World, ms", "Tamper check", "Call test, ms"]
    if not args.health:
        panels.append("Speed, Mbps")
    BOARD.start(run, panels)
    if not BOARD.on:
        if again:
            clear_screen()
        banner()
        print("  " + run["time"].replace("T", " "))
    try:
        if not args.speed:
            run["health"] = health_check(config, history)
        online = run.get("health", {}).get("internet", True)
        if online and not (args.health or args.speed or args.quick or args.url):
            # These use little data, so they run together. The call and speed tests run alone.
            with ThreadPoolExecutor(max_workers=3) as pool:
                path, world, tamper = (pool.submit(follow_path, "1.1.1.1"), pool.submit(ping_world),
                                       pool.submit(look_for_tampering))
                section(path_test, "1.1.1.1", path)
                run["world"] = section(world_test, world)
                section(tamper_test, tamper)
            run["call"] = section(call_test)
        if online and not args.health:
            link = run.get("health") or connection_info()
            run["speed"] = speed_test(args, link["adapter"], config)
        elif not online:
            heading("Speed")
            line("No reply from the internet, so the other tests were skipped.")
        show_average(run)
        BOARD.stop_clock()
        BOARD.took = f"Took {minutes(BOARD.elapsed())}"
    finally:
        clear_live()
        BOARD.finish()
    save_run(run)
    return 0


def section(test, *values):
    """Do one test. If it fails, the others go on."""
    try:
        return test(*values)
    except Exception as error:
        row("Test stopped", f"{type(error).__name__}: {error}")
        return None


def read_key(flush=True, watch=False):
    """Wait for one key, without Enter. Arrow keys give "up" and "down".

    With flush, ignore keys pressed before this moment (during a test).
    With watch, return "resize" if the size of the window changes."""
    size = shutil.get_terminal_size((80, 20))

    def resized():
        """True after a change, when the size is stable again."""
        now = shutil.get_terminal_size((80, 20))
        if now == size:
            return False
        while True:
            time.sleep(0.25)
            before, now = now, shutil.get_terminal_size((80, 20))
            if now == before:
                return now != size

    if SYSTEM == "Windows":
        import msvcrt
        while flush and msvcrt.kbhit():
            msvcrt.getwch()
        while watch and not msvcrt.kbhit():
            time.sleep(0.03)
            if resized():
                return "resize"
        key = msvcrt.getwch()
        if key in "\x00\xe0":       # arrow and function keys send two codes
            return {"H": "up", "P": "down"}.get(msvcrt.getwch(), "")
        if key == "\x03":
            raise KeyboardInterrupt
        return "enter" if key == "\r" else key.lower()
    import termios
    import tty
    terminal = sys.stdin.fileno()
    saved = termios.tcgetattr(terminal)
    try:
        tty.setcbreak(terminal, termios.TCSADRAIN)   # keep fast key presses
        if flush:
            termios.tcflush(terminal, termios.TCIFLUSH)
        while watch and not select.select([terminal], [], [], 0.1)[0]:
            if resized():
                return "resize"
        key = os.read(terminal, 1)
        if key == b"\x1b" and select.select([terminal], [], [], 0.05)[0]:
            key += os.read(terminal, 2)
    finally:
        termios.tcsetattr(terminal, termios.TCSADRAIN, saved)
    if not key:                    # the terminal closed
        raise EOFError
    names = {b"\x1b[A": "up", b"\x1bOA": "up", b"\x1b[B": "down", b"\x1bOB": "down",
             b"\n": "enter", b"\r": "enter"}
    return names.get(key, key.decode("utf-8", "replace").lower())


MENU = [
    ("1", "Full test", "100 s", "Network, speed, path, world, tamper and call tests", ["--full"]),
    ("2", "Quick test", "15 s", "Network check and one short speed test", ["--quick"]),
    ("3", "Network check", "5 s", "Adapter, Wi-Fi, DNS, clock and ping", ["--health"]),
    ("4", "Speed test", "80 s", "Download, upload and delay under load", ["--speed"]),
    ("5", "Live ping", "no limit", "Draws a graph and logs every drop", ["--live"]),
    ("6", "Throttle hunter", "90 s", "Checks if a long download gets slower. Uses lots of data", ["--throttle"]),
    ("7", "Path", "5 s", "Shows every hop to an address and who owns it", ["--path"]),
    ("8", "World ping", "3 s", "Delay to 11 cities", ["--world"]),
    ("9", "Tamper check", "5 s", "Checks if something is changing your DNS or web traffic", ["--tamper"]),
    ("0", "Call test", "12 s", "Counts lost and late packets, like on a voice call", ["--call"]),
    ("H", "History", "", "Averages of your last 30 tests", ["--history"]),
    ("S", "Settings", "", "Your homelab, devices, servers and test length", ["--settings"]),
    ("X", "Close", "", "", None),
]


def interactive():
    if "--no-wait" in sys.argv or not (sys.stdin and sys.stdin.isatty() and sys.stdout.isatty()):
        return False
    try:
        os.get_terminal_size(sys.stdout.fileno())      # on Windows, isatty is also true for NUL
        return True
    except (OSError, ValueError):
        return False


def choose(title, items, selected=0, breaks=(), note=""):
    """Show a menu. Items: (key, name, note, text, ...). Return the number selected.
    Breaks: the numbers of the items that have a divider above them."""
    first, draw = True, True
    while True:
        size = shutil.get_terminal_size((80, 20))
        width = size.columns - 3
        notes = note.splitlines()
        room = size.lines - len(items) - 4 - len(notes) - bool(notes)
        dividers = breaks if room >= 17 else ()          # a low window has no dividers
        if draw:
            second_screen(True)
            clear_screen()
            banner(short=room < 13)
            heading(title)             # notes come after it, so that a low window still shows them
            for text in notes:
                print("  " + text[:width])
            if notes and room >= 4:
                print()
            if room >= 17:
                print("  Arrow keys and Enter, or press the key\n")
        else:
            sys.stdout.write(f"\033[{len(items) + len(dividers)}A")
        for number, (key, name, extra, text, *_) in enumerate(items):
            mark = ">" if number == selected else " "
            item = f"{mark} {key}   {name:<17}{extra:<10}{text}"[:width].ljust(min(width, 90))
            if number in dividers:
                print("  " + paint("\u2500" * min(width, 90), GRAY))
            if number == selected:
                print("  " + paint(item, f"7;{ACCENT}"))
            else:
                print("  " + item[:2] + paint(item[2:3], f"1;{ACCENT}") + item[3:23]
                      + paint(item[23:33], GRAY) + item[33:])
        sys.stdout.flush()
        pressed = read_key(flush=first, watch=True)
        first, draw = False, pressed == "resize"
        if pressed in ("up", "down"):
            selected = (selected + (1 if pressed == "down" else -1)) % len(items)
        elif pressed == "enter":
            return selected
        else:
            for number, item in enumerate(items):
                if pressed == item[0].lower():
                    return number


def file_facts(url):
    """Check a test file. Return a short text for the user."""
    try:
        conn, response = open_url(url)
        size = response.getheader("Content-Length")
        conn.close()
        return f"it works, {int(size) / 1e6:.0f} MB" if size else "it works, size unknown"
    except (OSError, ValueError, http.client.HTTPException) as error:
        return f"it does not work: {explain(error)}"


def number(version):
    return [int(n) for n in version.split(".") if n]


def latest(timeout=8):
    """Return (version, program file) from GitHub."""
    conn, response = open_url(UPDATE_URL, timeout=timeout, tries=1)      # no redirect to another site
    try:
        source = response.read(5_000_000)
    finally:
        conn.close()
    match = re.search(rb'^VERSION = "(\d[\d.]*)"', source, re.M)
    if not match:
        raise ValueError("no version number in the file")
    return match.group(1).decode(), source


def changes(source):
    """What is new in this program file, as (version, text), newest first."""
    match = re.search(r"^CHANGES = (\{.*?^\})", source.decode("utf-8", "replace").replace("\r", ""), re.M | re.S)
    try:
        found = [(v, "".join(c for c in text if c.isprintable())) for v, text in ast.literal_eval(match[1]).items()
                 if number(v) > number(VERSION)]
    except (TypeError, ValueError, SyntaxError, AttributeError):
        return []
    return sorted(found, key=lambda change: number(change[0]), reverse=True)


def change_lines(source, width):
    return [("" if i else version).ljust(9) + part for version, text in changes(source)
            for i, part in enumerate(textwrap.wrap(text, max(20, width - 9)))]


def check_update():
    """Compare this version with the one on GitHub. Return a short text."""
    try:
        newest, source = latest()
    except (OSError, ValueError, http.client.HTTPException) as error:
        return f"Could not check for updates: {explain(error) if isinstance(error, OSError) else error}"
    if number(newest) > number(VERSION):
        return "\n".join([f"Version {newest} is available. This is {VERSION}. Get it at {HOME_PAGE}"]
                         + change_lines(source, 90))
    return f"No update. This is version {VERSION}, and GitHub has {newest}."


def find_git():
    """The installed git, never one in the current folder. Windows looks there first."""
    name = "git.exe" if SYSTEM == "Windows" else "git"
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        path = Path(folder.strip('"')) / name
        if path.is_absolute() and path.parent.resolve() != Path.cwd().resolve() and path.is_file():
            return str(path)
    raise OSError("git is not installed")


def install_update(version, source):
    """Replace this program. Return an error text, or "" if it worked."""
    here = Path(__file__).resolve()
    new = here.with_name("didymus.new.py")
    try:
        if (here.parent / ".git").exists():
            def git(*words):
                return subprocess.run([find_git(), "-C", str(here.parent), *words], stdin=subprocess.DEVNULL, timeout=60,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
            if b"dangerbunny17/" in git("remote", "get-url", "origin").stdout:
                git("pull", "--ff-only")
                if f'VERSION = "{version}"'.encode() in here.read_bytes():
                    return ""
                return "Not updated: git pull did not work. Run it yourself to see why."
        # Start the new file once, so that a damaged download cannot replace this one.
        new.write_bytes(source)
        test = subprocess.run([sys.executable, str(new), "--version"], stdin=subprocess.DEVNULL, timeout=30,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if test.returncode or version.encode() not in test.stdout:
            return "Not updated: the new version does not start on this computer."
        shutil.copymode(here, new)
        os.replace(new, here)
        return ""
    except (OSError, subprocess.SubprocessError) as error:
        return f"Not updated: {error}"
    finally:
        try:
            new.unlink()
        except OSError:
            pass


def restart():
    """Run the new version in this window, then close with its exit code."""
    second_screen(False)
    sys.stdout.flush()
    child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), *sys.argv[1:]])
    while True:
        try:
            code = child.wait()
            break
        except KeyboardInterrupt:      # Ctrl+C is for the new version
            pass
    os._exit(code)


def today():
    return f"{datetime.now():%Y-%m-%d}"


def offer_update(version, source, config):
    """Ask what to do with a new version. Return a note for the next menu."""
    size = shutil.get_terminal_size((80, 20))
    news, most = change_lines(source, min(size.columns - 4, 90)), max(3, size.lines - 14)
    if len(news) > most:
        news = news[:most - 1] + ["..."]
    note = "\n".join([f"Version {version} is out. You have {VERSION}."] + ([""] + news if news else []))
    answer = choose("Update DIDYMUS?", [("U", "Update now", "", ""), ("N", "Not now", "", "asks again tomorrow"),
                                        ("S", "Skip this version", "", "stays quiet until the next one")], note=note)
    if answer == 1:
        config["update_later"] = [version, today()]
        return ""
    if answer == 2:
        config["skip_version"] = version
        return f"Skipped version {version}."
    print("\n  Updating...", flush=True)
    error = install_update(version, source)
    if not error:
        restart()
    return error


def update_on_start():
    """Look for a new version. Silent unless there is one."""
    found = []
    try:
        config = load_config()
    except SystemExit:
        return ""
    if config.get("ask_updates") is False:
        return ""

    def look():
        try:
            found.append(latest(timeout=2))
        except (OSError, ValueError, http.client.HTTPException):
            pass

    thread = threading.Thread(target=look, daemon=True)        # a name lookup has no timeout
    thread.start()
    thread.join(2)
    if not found:
        return ""
    version, source = found[0]
    if (number(version) <= number(VERSION) or version == config.get("skip_version")
            or config.get("update_later") == [version, today()]):
        return ""
    note = offer_update(version, source, config)
    try:
        save_config(config)
    except OSError as error:
        note = f"Could not save the settings: {error}"
    return note


def web_address(text):
    try:
        part = urlsplit(text)
    except ValueError:
        return False
    return part.scheme in ("http", "https") and bool(part.hostname)


def ask_number(text, now, low, high):
    answer = input(f"\n  {text}, {low} to {high} (Enter = keep {now}): ").strip()
    return int(answer) if answer.isdigit() and low <= int(answer) <= high else now


def settings():
    """The settings screen. Values are saved in the .didymus folder."""
    place, note = 0, ""
    while True:
        config = load_config()
        homelab = config.get("homelab", private_homelab())
        devices = config["devices"]
        fixed = private_settings().get("servers") == "fixed"
        found = [item[1].split(", ")[0] for item in (config.get("servers") or {}).get("found", [])[:2]]
        chosen = "fixed by the private file" if fixed else ", ".join(found) or "found at the first speed test"
        items = [
            ("1", "Homelab file", "", urlsplit(homelab).hostname if homelab else "none"),
            ("2", "Add a device", "", ", ".join(devices) or "none"),
            ("3", "Remove a device", "", ""),
            ("4", "Speed servers", "", chosen),
            ("5", "Lock servers", "", "yes" if config.get("lock_servers") else "no"),
            ("6", "Seconds per test", "", str(config.get("seconds", SECONDS))),
            ("7", "Connections", "", str(config.get("streams", STREAMS))),
            ("8", "Check for updates", "", f"this is version {VERSION}"),
            ("9", "Ask about updates", "", "never" if config.get("ask_updates") is False else "yes"),
            ("X", "Back", "", ""),
        ]
        place = choose("Settings", items, place, note=note)
        note = ""
        key = items[place][0]
        if key == "X":
            return
        if key == "1":
            print("\n  A large file on your own server. See the README.")
            answer = input("  Address (Enter = keep, off = remove): ").strip()
            if answer.lower() == "off":
                config["homelab"] = ""
                note = "Homelab file removed."
            elif web_address(answer):
                config["homelab"] = answer
                print("  Checking...")
                note = f"Homelab file saved: {file_facts(answer)}."
            elif answer:
                note = "Not saved: the address must start with http:// or https://"
        elif key == "2":
            name = input("\n  Name, for example NAS: ").strip()
            target = input("  Address, for example 192.168.1.50 or 192.168.1.60:32400: ").strip() if name else ""
            if name and target:
                devices[name] = target
                print("  Checking...")
                note = f"{name} saved: {'no reply' if 'no reply' in check_device(target) else 'it answers'}."
        elif key == "3" and devices:
            name = input(f"\n  Name ({', '.join(devices)}): ").strip()
            match = next((d for d in devices if d.lower() == name.lower()), None)
            if match:
                del devices[match]
                note = f"{match} removed."
        elif key == "4" and not fixed:
            print()
            speed_servers(config, search=True)
            clear_live()
            servers = (config.get("servers") or {}).get("found") or []
            note = "Closest: " + ", ".join(f"{n.split(', ')[0]} {d:.0f} ms" for d, n, _ in servers[:4])
        elif key == "8":
            print("\n  Checking...")
            try:
                newest, source = latest()
                newer = number(newest) > number(VERSION)
            except (OSError, ValueError, http.client.HTTPException):
                newer = False
            note = offer_update(newest, source, config) if newer else check_update()
        elif key == "9":
            config["ask_updates"] = config.get("ask_updates") is False
        elif key == "5":
            config["lock_servers"] = not config.get("lock_servers")
        elif key == "6":
            config["seconds"] = ask_number("Seconds for each speed test", config.get("seconds", SECONDS), 3, 60)
        elif key == "7":
            config["streams"] = ask_number("Connections at the same time", config.get("streams", STREAMS), 1, 32)
        try:
            save_config(config)
        except OSError as error:
            note = f"Could not save the settings: {error}"


def ask_path():
    host = input("\n  Address or name (Enter = 1.1.1.1): ").strip()
    return ["--path", host] if host and not host.startswith("-") else ["--path"]


def minutes(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def next_step():
    """Keep the window open, also after an error. Return r, m or x."""
    if not interactive():
        BOARD.close(keep=True)
        if BOARD.took:
            print(f"  {BOARD.took}")
        return "x"

    def ask():
        print("\n" + " " * max(2, BOARD.margin) + "R = run again    M = menu    X = close"
              + (f"    {BOARD.took}" if BOARD.took else ""), flush=True)

    ask()
    shape, first = (BOARD.columns(), _second_screen), True
    while True:
        key = read_key(flush=first, watch=True)
        first = False
        if key == "resize" and BOARD.shown:
            # On the normal screen, draw again only if needed.
            size = shutil.get_terminal_size((80, 20))
            fits = len(BOARD.lines()) + 3 <= size.lines
            if fits or (BOARD.columns(), fits) != shape or BOARD.drawn > size.columns:
                BOARD.show()
                ask()
                shape = (BOARD.columns(), fits)
        if key in ("r", "m", "x"):
            BOARD.close(keep=key == "x")
            print()
            return key


def windows_colors():
    """Turn on colors in the old Windows console."""
    if SYSTEM == "Windows" and sys.stdout.isatty():
        library, mode = ctypes.WinDLL("kernel32"), ctypes.c_uint32()
        library.GetStdHandle.restype = ctypes.c_void_p
        screen = ctypes.c_void_p(library.GetStdHandle(-11))
        if library.GetConsoleMode(screen, ctypes.byref(mode)):
            library.SetConsoleMode(screen, mode.value | 4)


def start():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    windows_colors()
    if "DIDYMUS_DIR" not in os.environ:
        move_old_settings()        # before the menu, because the settings screen can save
    arguments, again, step = sys.argv[1:], False, "r"
    if not arguments and interactive():
        again, step = True, "m"
    code = place = 0
    note = update_on_start() if again else ""
    while step != "x":
        if step == "m":
            place = choose("Select a test", MENU, place, (4, 10), note)
            note = ""
            arguments = MENU[place][-1]
            if arguments is None:
                second_screen(False)
                break
            if arguments == ["--settings"]:
                settings()
                continue
            if arguments == ["--path"]:
                arguments = ask_path()
            second_screen(False)       # the menu goes away
        code = 1
        try:
            code = main(again, arguments)
        except KeyboardInterrupt:
            BOARD.close(keep=True)
            clear_live()
            print("\nStopped.")
            code = 130
        except SystemExit as stop:
            BOARD.close(keep=True)
            if isinstance(stop.code, str):
                print(stop.code)
            else:
                code = stop.code
        except Exception:
            BOARD.close(keep=True)
            traceback.print_exc()
        again = True
        step = next_step()
    return code


if __name__ == "__main__":
    try:
        sys.exit(start())
    except (KeyboardInterrupt, EOFError):
        print()
