"""Call test and throttle hunter, with servers in this computer that lose, delay and slow down traffic."""
import http.server
import re
import socket
import struct
import threading
import time

from common import check, equal, finish, output, program as p


def between(name, value, low, high):
    check(name, value is not None and low <= value <= high, f"{value} is not from {low} to {high}")


# ---- call test: one server loses 1 of 10 packets, one delays 1 of 20, one is off
def call_server(lose=0, delay=0):
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind(("127.0.0.1", 0))

    def work():
        count = 0
        while True:
            packet, sender = server.recvfrom(999)
            count += 1
            if packet[:2] != b"\0\1" or struct.unpack(">H", packet[2:4])[0] != len(packet) - 20:
                wrong.append(packet)
            if lose and count % lose == 0:
                continue
            late = delay and count % delay == 1
            threading.Timer(0.35 if late else 0.02, server.sendto, (b"\1\1\0\0" + packet[4:20], sender)).start()

    threading.Thread(target=work, daemon=True).start()
    return "127.0.0.1", server.getsockname()[1]


wrong, levels = [], []
off = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)     # it holds the port, but never answers
off.bind(("127.0.0.1", 0))
real_verdict = p.verdict
p.verdict = lambda level, text: (levels.append(level), real_verdict(level, text))
p.CALL_SERVERS = [("Loses", *call_server(lose=10)), ("Delays", *call_server(delay=20)), ("Off", *off.getsockname())]
result, text = output(p.call_test, 4)
equal("call: packets are correct STUN", wrong, [])
equal("call: only servers that answer have numbers", sorted(result), ["Delays", "Loses"])
check("call: the third server gives no reply", re.search(r"Off +no reply", text), text)
loses, delays = result.get("Loses", {}), result.get("Delays", {})
between("call: 10 % loss is found", loses.get("loss_pct"), 7, 12)
between("call: lost is not late", loses.get("late_pct"), 0, 1.5)
between("call: delay of 20 ms", loses.get("avg_ms"), 19, 80)
between("call: 5 % late is found", delays.get("late_pct"), 4, 9)
between("call: late is not lost", delays.get("loss_pct"), 0, 1.5)
equal("call: verdict", levels, ["bad"])

# ---- throttle hunter: 160 Mbps for 6 s, then 40 Mbps
lock, begin, free = threading.Lock(), [None], [0.0]


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "9000000000")
        self.end_headers()
        try:
            while True:
                with lock:
                    now = time.time()
                    begin[0] = begin[0] or now
                    speed = 160 if now - begin[0] < 6 else 40
                    free[0] = max(free[0], now - 0.03) + 16384 * 8 / speed / 1e6
                    rest = free[0] - now
                if rest > 0:
                    time.sleep(rest)
                self.wfile.write(b"x" * 16384)
        except OSError:
            pass


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, *_):
        pass


server = Server(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
p.LATENCY_TARGET, p.SECONDS = ("127.0.0.1", server.server_port), 1


class Arguments:
    seconds, streams, url = 16, 4, [f"http://127.0.0.1:{server.server_port}/f"]


levels.clear()
_, text = output(p.throttle_test, Arguments, {}, Arguments.seconds)


def number(label):
    match = re.search(rf"^  {label} +([+-]?[\d.]+) (?:Mbps|%)", text, re.M)
    return float(match.group(1)) if match else None


between("throttle: speed at the start", number(r"First \d+ s"), 100, 180)
between("throttle: speed at the end", number(r"Last \d+ s"), 30, 50)
between("throttle: change", number("Change"), -82, -55)
between("throttle: 4 connections", number("4 connections"), 28, 55)
between("throttle: 1 connection", number("1 connection"), 28, 55)
equal("throttle: verdict", levels, ["bad"])
check("throttle: graph and data used", "Mbps +---" in text and re.search(r"Data used: 0\.[12]\d GB", text), text)
finish()
