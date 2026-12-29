"""Text from system programs, and DNS answers."""
import os
import socket
import struct
import subprocess
import sys
import threading
import time

from common import check, equal, finish, program as p

T = "1.1.1.1"
for name, text, wanted in (
        ("Windows, a stop", "\nPinging 1.1.1.1 with 32 bytes of data:\nReply from 10.0.0.1: TTL expired in transit.\n\n"
         "Ping statistics for 1.1.1.1:\n    Packets: Sent = 1, Received = 1, Lost = 0 (0% loss),", "10.0.0.1"),
        ("Windows, no reply", "Pinging 1.1.1.1 with 32 bytes of data:\nRequest timed out.\n\nPing statistics for 1.1.1.1:", None),
        ("Windows, the target", "Reply from 1.1.1.1: bytes=32 time=9ms TTL=57", T),
        ("Linux, a stop", "PING 1.1.1.1 (1.1.1.1) 56(84) bytes of data.\nFrom 192.168.1.1 icmp_seq=1 Time to live exceeded",
         "192.168.1.1")):
    equal(f"path: {name}", p.parse_hop(text, T), wanted)

NETSH = """
There is 1 interface on the system:

    Name                   : Wi-Fi
    Physical address       : aa:bb:cc:dd:ee:ff
    State                  : connected
    SSID                   : Example
    Band                   : 5 GHz
    Channel                : 149
    Radio type             : 802.11ax
    Signal                 : 86%
    Rssi                   : -57
"""
p.SYSTEM = "Windows"
p.command = lambda *a, **k: NETSH
equal("Wi-Fi on Windows", p.wifi_info("Wi-Fi"), [("Wi-Fi signal", "86%, -57 dBm"), ("Wi-Fi channel", "149, 5 GHz, 802.11ax")])
p.command = lambda *a, **k: "error: location permission"
equal("Wi-Fi without permission", p.wifi_info("Wi-Fi"), [])

# A DNS server in this computer. Its answers use compressed names.
dns = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
dns.bind(("127.0.0.1", 0))
PORT = dns.getsockname()[1]


def serve():
    while True:
        question, sender = dns.recvfrom(999)
        end = 12
        while question[end]:
            end += question[end] + 1
        kind = struct.unpack(">H", question[end + 1:end + 3])[0]
        first = question[13:13 + question[12]].decode()
        if first == "none":
            answers = []
        elif kind == 1:            # an alias, then two addresses
            answers = [(5, b"\xc0\x0c"), (1, bytes([9, 8, 7, 6])), (1, bytes([1, 2, 3, 4]))]
        else:
            text = (b"13335 | US | arin | 2010-07-14 | CLOUDFLARENET - Cloudflare, Inc., US" if first.startswith("AS")
                    else b"13335 | 1.1.1.0/24 | AU")
            answers = [(16, bytes([len(text)]) + text)]
        dns.sendto(question[:2] + struct.pack(">5H", 0x8180, 1, len(answers), 0, 0) + question[12:end + 5]
                   + b"".join(b"\xc0\x0c" + struct.pack(">2HIH", t, 1, 60, len(d)) + d for t, d in answers), sender)


threading.Thread(target=serve, daemon=True).start()


class LocalDNS(socket.socket):
    def sendto(self, data, address):
        return super().sendto(data, ("127.0.0.1", PORT) if address[1] == 53 else address)


p.socket.socket = LocalDNS
equal("DNS: addresses after an alias", p.dns_query("wikipedia.org"), ["9.8.7.6", "1.2.3.4"])
equal("DNS: no addresses", p.dns_query("none.com"), [])
equal("DNS: text", p.dns_query("x.y", "TXT"), ["13335 | 1.1.1.0/24 | AU"])
equal("owner: public address", p.owner("1.1.1.1"), "Cloudflare, Inc.")
equal("owner: private address", p.owner("10.0.0.1"), "private network")
equal("owner: address inside a provider", p.owner("100.70.1.1"), "ISP internal")

for text, wanted in (("https://github.com/some/page?x=1", "github.com"), ("github.com/page", "github.com"),
                     ("http://example.com:8080", "example.com"), ("1.1.1.1", "1.1.1.1"), ("NAS", "nas")):
    equal(f"path: {text}", p.host_name(text), wanted)

# ---- places of routers
washington, sweden, london = (38.9, -77.0), (67.9, 20.2), (51.5, -0.1)
equal("3 ms is too fast for Sweden", p.too_far(washington, sweden, 3.0), True)
equal("80 ms is possible for London", p.too_far(washington, london, 80.0), False)
equal("3 ms is possible in the same city", p.too_far(washington, (39.0, -77.5), 3.0), False)
equal("no position: no opinion", p.too_far(None, sweden, 3.0), False)
real, answers = p.get_facts, {}
p.get_facts = lambda url: answers["one" if "ipinfo" in url else "two"]
US = {"city": "Ashburn", "region": "Virginia", "country": "US", "loc": "39.0,-77.5"}
for name, one, two, wanted in (
        ("both agree", US, {"country_code": "US"}, ("Ashburn, Virginia", (39.0, -77.5))),
        ("they do not agree", US, {"country_code": "SE"}, ("", None)),
        ("only the first answers", US, {}, ("Ashburn, Virginia", (39.0, -77.5))),
        ("no answer", {}, {}, ("", None)),
        ("another country", {"city": "London", "country": "GB", "loc": "bad"}, {}, ("London, GB", None)),
        ("many places", {"anycast": True, "city": "Brisbane"}, {}, ("many places", None))):
    answers.update(one=one, two=two)
    equal(f"place: {name}", p.find_place("8.8.8.8"), wanted)
equal("place: a private address is not sent", (p.find_place("192.168.1.1"), p.find_place("100.64.0.1")), (("", None),) * 2)
p.get_facts = real

if os.name == "nt":                # the direct ping of Windows, on this computer only
    found = p.windows_ping("127.0.0.1", 3)
    equal("windows_ping: three replies", [(status, address) for status, address, _ in found], [(0, "127.0.0.1")] * 3)
    check("windows_ping: short times", all(0 <= ms < 1000 for _, _, ms in found), found)
    link = p.windows_adapter()
    check("windows_adapter: all facts", set(link) == {"gateway", "adapter", "mbps", "wifi"} and link["adapter"], link)
    equal("ping: no loss to this computer", p.ping("127.0.0.1", 2)["loss"], 0.0)

# ---- the first answer wins, and a blocked server does not stop it
def wait(item):
    time.sleep(item[0])
    return item[1]


start = time.time()
equal("first answer", p.first_answer(wait, [(1.5, "slow"), (0.1, None), (0.2, {}), (0.3, 0.0)]), 0.0)
check("first answer: no wait for the slow one", time.time() - start < 1.2)
equal("first answer: none", p.first_answer(wait, [(0, None), (0, {})]), None)

# ---- on Windows, isatty is true for NUL
done = subprocess.run([sys.executable, p.__file__, "--version"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, timeout=20)
equal("no input and no output: it ends", done.returncode, 0)

# ---- how long the test took
equal("minutes", [p.minutes(n) for n in (0, 9.9, 71.73, 600)], ["0:00", "0:09", "1:11", "10:00"])
board = p.Dashboard()
board.begin = time.monotonic() - 71.5
for width in (63, 109, 90):
    top = board.results(11, width)[0]
    equal(f"clock in the box, {width} wide", (" 1:11 " in top, p.visible(top)), (True, width))
board.stop_clock()
board.begin -= 10
equal("clock: stopped", p.minutes(board.elapsed()), "1:21")
finish()
