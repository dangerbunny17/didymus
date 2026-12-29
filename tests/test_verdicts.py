"""The verdicts must use the limits in the README."""
from common import check, equal, finish, output, program as p

said = []
real_verdict, p.verdict = p.verdict, lambda level, text: said.append((level, text))


def expect(name, function, values, *wanted):
    """Wanted: (level, a part of the text) for each verdict, in order."""
    said.clear()
    function(*values)
    check(name, len(said) == len(wanted) and all(
        level == a and part in text for (level, text), (a, part) in zip(said, wanted)),
        f"expected: {wanted}\nactual:   {said}")


def loss(router, *internet):
    return ({"loss": router} if router is not None else None,
            {name: {"loss": value} for name, value in zip(("Cloudflare", "Google", "Quad9"), internet)})


NO_LOSS, AFTER = ("good", "No loss."), ("bad", "The loss starts after the router")
expect("ping: no loss", p.ping_verdict, loss(0, 0, 0, 0), NO_LOSS)
expect("ping: one server", p.ping_verdict, loss(0, 10, 0, 0), ("good", "Only Cloudflare lost packets"))
expect("ping: after the router", p.ping_verdict, loss(0, 10, 20, 10), AFTER)
expect("ping: before the router", p.ping_verdict, loss(10, 10, 20, 10), ("bad", "between you and the router"))
expect("ping: router ignores ping", p.ping_verdict, loss(100, 10, 20, 0), AFTER)
expect("ping: nothing answers", p.ping_verdict, loss(None, 100, 100, 100), ("bad", "No ping reply"))

for rise, level, part in ((0, "good", "which is fine"), (29, "good", "which is fine"), (30, "fair", "may lag"),
                          (99, "fair", "may lag"), (100, "bad", "will lag"), (390, "bad", "will lag")):
    wanted = (level, f"rises {rise} ms"), (level, part)
    for direction, values in (("download", (10 + rise, 10)), ("upload", (10, 10 + rise))):
        result = {"idle_ms": 10, "down_ms": values[0], "up_ms": values[1]}
        expect(f"load: {direction} +{rise} ms, number", p.load_verdict, (result,), wanted[0])
        expect(f"load: {direction} +{rise} ms, text", p.load_verdict, (result,), wanted[1])
expect("load: faster under load", p.load_verdict, ({"idle_ms": 30, "down_ms": 20},), ("good", "rises 0 ms"))
expect("load: no numbers, no verdict", p.load_verdict, ({},))

GOOD, FAIR, BAD = ("good", "Good for voice"), ("fair", "may cut out"), ("bad", "Bad for calls")


def call(average=20, jitter=3, lost=0, late=0):
    return {"avg_ms": average, "jitter_ms": jitter, "loss_pct": lost, "late_pct": late}


for name, numbers, wanted in (
        ("clean", call(), GOOD), ("1 % missing", call(lost=1), GOOD), ("1.1 % missing", call(lost=1.1), FAIR),
        ("5 % missing", call(lost=5), FAIR), ("5.1 % missing", call(lost=5.1), BAD),
        ("lost and late add up", call(lost=3, late=3), BAD), ("late only", call(late=3), FAIR),
        ("jitter 30", call(jitter=30), GOOD), ("jitter 31", call(jitter=31), FAIR),
        ("jitter 60", call(jitter=60), FAIR), ("jitter 61", call(jitter=61), BAD),
        ("delay 300", call(300), GOOD), ("delay 301", call(301), FAIR),
        ("delay 800", call(800), FAIR), ("delay 801", call(801), BAD)):
    expect(f"call: {name}", p.call_verdict, ({"a": numbers},), wanted)
expect("call: the best server counts", p.call_verdict, ({"a": call(lost=50), "b": call()},), GOOD)
expect("call: no reply", p.call_verdict, ({},), ("bad", "No reply"))

for last, level, part in ((120, "good", "No sign of throttling"), (81, "good", "No sign of throttling"), (79, "fair", "fell 21 %"),
                          (51, "fair", "fell 49 %"), (50, "bad", "fell 50 %"), (29, "bad", "fell 71 %")):
    expect(f"throttle: 100 to {last}", p.throttle_verdict, (100, last), (level, part))

ISSUERS = {"w": "Let's Encrypt", "g": "Sectigo Limited", "d": "DigiCert Inc"}
YES, CLEAN = [True] * 3, "No sign of tampering."
CATCH, INVENT = ("bad", "redirects DNS"), ("bad", "names that don't exist")
for name, values, wanted in (
        ("clean", (0, YES, False, "unchanged", ISSUERS), [("good", CLEAN)]),
        ("one DNS answer differs", (0, [True, False, True], False, "unchanged", ISSUERS), [("good", "big sites do that")]),
        ("some checks fail", (0, [None, True, True], False, "no answer: timed out", ISSUERS), [("fair", "got no reply")]),
        ("DNS redirect", (3, YES, True, "unchanged", ISSUERS), [CATCH, INVENT]),
        ("company filter", (0, YES, False, "unchanged", {**ISSUERS, "g": "Zscaler Inc."}), [("bad", "traffic: Zscaler Inc.")]),
        ("bad certificate", (0, YES, False, "unchanged", {**ISSUERS, "g": "certificate check failed"}),
         [("bad", "certificate that is not trusted")]),
        ("certificate timeout", (0, YES, False, "unchanged", {**ISSUERS, "g": "no answer: timed out"}),
         [("fair", "got no reply")]),
        ("hotel sign-in page", (3, [False] * 3, True, "CHANGED", ISSUERS),
         [CATCH, INVENT, ("bad", "doesn't match"), ("bad", "sign-in page")])):
    expect(f"tamper: {name}", p.tamper_verdict, values, *wanted)

p.verdict = real_verdict
_, text = output(p.verdict, "good", "word " * 30)
check("a long verdict is split in lines", len(text.splitlines()) > 2 and max(map(len, text.splitlines())) <= 52, text)
equal("a long verdict has one dot", text.count("\u25cf"), 1)

# A character can show two colors, or one color and nothing.
cells = [set(up[x:x + 2] + low[x:x + 2]) for up, low in zip(p.LOGO[::2], p.LOGO[1::2]) for x in range(0, len(up), 2)]
check("logo: at most two colors in a character", all(len(cell) <= 2 for cell in cells))
for p.COLOR in (True, False):
    equal(f"logo: size, color {p.COLOR}", [p.visible(text) for text in p.logo()], [20] * 7)
finish()
