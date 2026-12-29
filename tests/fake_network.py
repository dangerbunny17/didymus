"""A network that always gives the same kind of answers. No packet leaves this computer."""
import ipaddress
import itertools
import os
import random
import re

from common import program

HOPS = ["10.0.0.1", None, None, "203.0.113.1", "198.51.100.9", "198.51.100.20", None, "203.0.113.7"]
WEB = "104.16.1.1"


class Answer:
    def __init__(self, body=b"success\n"):
        self.body = body

    def read(self, *_):
        return self.body

    def close(self):
        pass


def install(seconds_per_transfer=0.0):
    p, dice, count = program, random.Random(1), itertools.count()
    real_open, real_lookup = p.open_url, p.socket.getaddrinfo

    def ping(host, times=10):
        if host == "198.51.100.20":
            return {"loss": 100.0}
        return {"loss": 0.0, "min": 5.0, "avg": 5.0 + next(count) % 7, "max": 19.0, "jitter": 4.3}

    def lookup(host, *values, **names):
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if re.fullmatch(r"[a-z]{18}\.com", host):          # the invented names of the tamper check
                raise p.socket.gaierror("no such name")
            return [(2, 1, 0, "", (WEB, 443))]
        return real_lookup(host, *values, **names)

    def open_url(url, *values, **names):
        if url.startswith("http://127.0.0.1:"):                 # a server inside the test
            return real_open(url, *values, **names)
        if url == p.UPDATE_URL and "TEST_UPDATE" in os.environ:
            return Answer(), Answer(b'VERSION = "99.0"\nCHANGES = {\n    "99.0": "A test change.",\n}\n')
        return Answer(), Answer()

    def transfer(self, seconds, label, start=""):
        p.transfer_progress(label, start, self.upload, 123.4, 0.5)     # drawn one time, then it waits
        p.time.sleep(seconds_per_transfer)
        if "RackNerd" in label:
            raise OSError("CERTIFICATE_VERIFY_FAILED")
        speed = dice.uniform(230, 320)
        for step in range(50):
            p.BOARD.feed("up" if self.upload else "down", speed * min(1, (step + 4) / 9) * dice.uniform(0.88, 1.08))
        return speed, speed - 20, speed + 20, 10 ** 8, [14.5] * 6

    def call_test():
        p.heading("Call test, ms")
        p.row("Cloudflare", "  11.2   48.0    3.1    0.0    0.0", 14)
        numbers = {"Cloudflare": {"avg_ms": 11, "jitter_ms": 3, "loss_pct": 0, "late_pct": 0}}
        p.call_verdict(numbers)
        return numbers

    p.connection_info = lambda: {"gateway": "10.0.0.1", "adapter": "Wi-Fi", "mbps": 286, "wifi": True}
    p.router = lambda: "10.0.0.1"
    p.wifi_info = lambda adapter: [("Wi-Fi signal", "86%, -57 dBm"), ("Wi-Fi channel", "149, 5 GHz, 802.11ax")]
    p.ping, p.call_test, p.open_url, p.Transfer.run = ping, call_test, open_url, transfer
    p.socket.getaddrinfo = lookup
    p.tcp_ms = lambda *a, **k: dice.uniform(60, 190)
    p.dns_system, p.dns_direct, p.clock_offset = lambda *a: 106.0, lambda *a: 18.0, lambda: 0.03
    p.dns_encrypted, p.dns_query = lambda *a: [WEB], lambda *a: None
    p.public_ip = lambda: "203.0.113.146"
    p.certificate_issuer = lambda host: "Let's Encrypt"
    p.shutil.which = lambda name: "/bin/ping"
    p.find_hop = lambda target, stop: (HOPS + [target])[stop - 1] if stop <= len(HOPS) else target
    p.owner = lambda address: "private network" if address == "10.0.0.1" else "Example Networks Inc"
