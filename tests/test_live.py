"""Live ping must find the drops, and say if the router was lost too. Takes 10 seconds."""
import re
import threading

from common import check, equal, finish, output, program as p

GATEWAY = "10.0.0.1"
#          second:  0      1      2      3      4      5      6      7      8      9
ANSWERS = {"1.1.1.1": [True, True, True, False, False, False, True, True, False, True],
           "8.8.8.8": [True, False, True, False, False, False, True, True, False, True],
           GATEWAY: [True, True, True, True, True, True, True, True, False, True]}
place, lock, first = dict.fromkeys(ANSWERS, 0), threading.Lock(), [True]


def ping(host, count=1):
    with lock:
        if first[0]:               # the question "does ping work here?"
            first[0] = False
            return {"avg": 9.0, "loss": 0.0}
        number, place[host] = place[host], place[host] + 1
    return {"avg": 9.0, "loss": 0.0} if ANSWERS[host][number] else {"loss": 100.0}


p.ping, p.connection_info = ping, lambda: {"gateway": GATEWAY}
_, text = output(p.live_mode, 10)
equal("each host was pinged 10 times", place, dict.fromkeys(ANSWERS, 10))
drops = p.DROPS_FILE.read_text(encoding="utf-8").splitlines()
equal("two drops in the file (one server alone is not a drop)", len(drops), 2)
found = [re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d  (\d+) s +(internet|router and internet)", d) for d in drops]
check("each line has time, length and place", all(found), drops)
if len(drops) == 2 and all(found):
    check("the first drop is about 3 s", int(found[0].group(1)) in (3, 4), drops[0])
    equal("the first drop: internet only", found[0].group(2), "internet")
    check("the second drop is about 1 s", int(found[1].group(1)) in (1, 2), drops[1])
    equal("the second drop: router too", found[1].group(2), "router and internet")
check("the drops are on the screen", text.count("  Drop: ") == 2 and "Drops: 2 " in text, text)
finish()
