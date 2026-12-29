"""The choice of speed test servers, with delays that are calculated from the distance."""
import json
import math
import zlib

from common import check, equal, finish, program as p

# Latitude and longitude of the server cities, and of users in many countries.
CITIES = {
    "Ashburn": (39, -77.5), "Atlanta": (33.7, -84.4), "Boston": (42.4, -71), "Chicago": (41.9, -87.6),
    "Dallas": (32.8, -96.8), "Denver": (39.7, -105), "Houston": (29.8, -95.4), "Miami": (25.8, -80.2),
    "Seattle": (47.6, -122.3), "Toronto": (43.7, -79.4), "Vancouver": (49.3, -123.1), "Bogota": (4.7, -74),
    "Lima": (-12, -77), "Queretaro": (20.6, -100.4), "Santiago": (-33.4, -70.7), "Amsterdam": (52.4, 4.9),
    "Athens": (38, 23.7), "Dublin": (53.3, -6.3), "Frankfurt": (50.1, 8.7), "Lisbon": (38.7, -9.1),
    "London": (51.5, -0.1), "Madrid": (40.4, -3.7), "Milan": (45.5, 9.2), "Oslo": (59.9, 10.7),
    "Paris": (48.9, 2.3), "Stockholm": (59.3, 18.1), "Vienna": (48.2, 16.4), "Warsaw": (52.2, 21),
    "Fujairah": (25.1, 56.3), "Istanbul": (41, 29), "Johannesburg": (-26.2, 28), "Lagos": (6.5, 3.4),
    "Singapore": (1.35, 103.8), "Tokyo": (35.7, 139.7), "Auckland": (-36.8, 174.8), "Melbourne": (-37.8, 145),
    "Sydney": (-33.9, 151.2), "Honolulu": (21.3, -157.9), "Bangalore": (13, 77.6), "Delhi": (28.6, 77.2),
    "Mumbai": (19, 72.9), "Osaka": (34.7, 135.5), "Seoul": (37.6, 127), "Hillsboro": (45.5, -123),
    "Falkenstein": (50.5, 12.4), "Helsinki": (60.2, 24.9), "Nuremberg": (49.5, 11), "Strasbourg": (48.6, 7.8),
    "Nairobi": (-1.3, 36.8), "Taipei": (25, 121.5), "Los Angeles": (34, -118.2), "New York": (40.7, -74),
    "San Jose": (37.3, -121.9), "Buenos Aires": (-34.6, -58.4), "Sao Paulo": (-23.5, -46.6),
    "Tel Aviv": (32.1, 34.8), "Hong Kong": (22.3, 114.2), "Kuala Lumpur": (3.1, 101.7), "New Jersey": (40.6, -74.3),
    "Silicon Valley": (37.4, -122), "Mexico City": (19.4, -99.1)}
USERS = {
    "Minneapolis US": (45, -93.3), "Phoenix US": (33.4, -112), "Salt Lake US": (40.8, -111.9),
    "Kansas City US": (39.1, -94.6), "Anchorage US": (61.2, -149.9), "Fargo US": (46.9, -96.8),
    "Boise US": (43.6, -116.2), "New Orleans US": (30, -90), "Calgary CA": (51, -114), "Winnipeg CA": (49.9, -97.1),
    "Montreal CA": (45.5, -73.6), "Halifax CA": (44.6, -63.6), "Guadalajara MX": (20.7, -103.3),
    "Monterrey MX": (25.7, -100.3), "Tijuana MX": (32.5, -117), "Havana CU": (23.1, -82.4),
    "Guatemala GT": (14.6, -90.5), "Panama PA": (9, -79.5), "Caracas VE": (10.5, -66.9),
    "San Juan PR": (18.5, -66.1), "Quito EC": (-0.2, -78.5), "La Paz BO": (-16.5, -68.1), "Rio BR": (-22.9, -43.2),
    "Brasilia BR": (-15.8, -47.9), "Recife BR": (-8, -34.9), "Manaus BR": (-3.1, -60),
    "Montevideo UY": (-34.9, -56.2), "Rome IT": (41.9, 12.5), "Bucharest RO": (44.4, 26.1), "Kyiv UA": (50.5, 30.5),
    "Moscow RU": (55.8, 37.6), "Reykjavik IS": (64.1, -21.9), "Casablanca MA": (33.6, -7.6),
    "Algiers DZ": (36.8, 3.1), "Cairo EG": (30, 31.2), "Khartoum SD": (15.5, 32.6), "Addis Ababa ET": (9, 38.7),
    "Accra GH": (5.6, -0.2), "Dakar SN": (14.7, -17.4), "Kinshasa CD": (-4.3, 15.3), "Luanda AO": (-8.8, 13.2),
    "Cape Town ZA": (-33.9, 18.4), "Harare ZW": (-17.8, 31), "Riyadh SA": (24.7, 46.7), "Tehran IR": (35.7, 51.4),
    "Baghdad IQ": (33.3, 44.4), "Karachi PK": (24.9, 67), "Lahore PK": (31.5, 74.3), "Dhaka BD": (23.8, 90.4),
    "Colombo LK": (6.9, 79.9), "Kolkata IN": (22.6, 88.4), "Almaty KZ": (43.2, 76.9), "Tashkent UZ": (41.3, 69.2),
    "Bangkok TH": (13.8, 100.5), "Hanoi VN": (21, 105.8), "Ho Chi Minh VN": (10.8, 106.7), "Manila PH": (14.6, 121),
    "Jakarta ID": (-6.2, 106.8), "Beijing CN": (39.9, 116.4), "Shanghai CN": (31.2, 121.5),
    "Ulaanbaatar MN": (47.9, 106.9), "Perth AU": (-32, 115.9), "Brisbane AU": (-27.5, 153),
    "Adelaide AU": (-34.9, 138.6), "Wellington NZ": (-41.3, 174.8), "Suva FJ": (-18.1, 178.4)}


def miles(a, b):
    r = math.pi / 180
    h = (math.sin((b[0] - a[0]) * r / 2) ** 2
         + math.cos(a[0] * r) * math.cos(b[0] * r) * math.sin((b[1] - a[1]) * r / 2) ** 2)
    return 7918 * math.asin(math.sqrt(h))


NAMES = {url: name for name, _, url in p.SERVERS}
cities = {name.split(", ")[0] for name in NAMES.values()}
equal("no address is in the list twice", len(NAMES), len(p.SERVERS))
check("each server city has a position in this test", cities <= set(CITIES), cities - set(CITIES))
nearest = {user: min(miles(place, CITIES[c]) for c in cities) for user, place in USERS.items()}
near = sum(distance <= 1000 for distance in nearest.values())
check("3 of 4 users have a server in 1000 miles", near >= 0.75 * len(USERS), f"{near} of {len(USERS)}")
check("no user is more than 1700 miles from a server", max(nearest.values()) <= 1700, max(nearest.items(), key=lambda i: i[1]))

here, asked = [None], []


def delay(url):
    asked.append(url)
    return miles(here[0], CITIES[NAMES[url].split(", ")[0]]) / 50 + 3 + zlib.crc32(url.encode()) % 7 / 10


def score(url):
    """The slow company must be a last choice."""
    return delay(url) + (p.SLOW_MS if NAMES[url].endswith(p.SLOW_COMPANY) else 0)


def company(name):
    return name.split(", ")[1]


p.server_delay = delay
for user, place in USERS.items():
    here[0] = place
    found = p.find_servers(user[-2:])
    best = min(score(url) for url in NAMES)
    problems = []
    if score(found[0][2]) > best + 1:
        problems.append(f"first is {found[0]}, best score is {best:.1f}")
    if len({f[2] for f in found}) != len(found) or not 2 <= len(found) <= 5:
        problems.append(f"found {found}")
    if any(company(NAMES[u]) not in (company(found[0][1]), p.SLOW_COMPANY) and delay(u) <= found[0][0] + 24
           and u in {f[2] for f in found} for u in NAMES) and company(found[1][1]) == company(found[0][1]):
        problems.append(f"the first two are the same company: {found[:2]}")
    check(f"servers for {user}", not problems, "\n".join(problems))

here[0] = CITIES["Denver"]          # the slow company is in Denver, and the next company is about 13 ms away
found = p.find_servers("US")
check("the slow company is not first, even if it is closest",
      min(NAMES, key=delay) in {u for u in NAMES if company(NAMES[u]) == "DataPacket"}
      and "DataPacket" not in [company(f[1]) for f in found[:2]], found)

# ---- save the choice, use it again, move, lock
where = {"loc": "US", "colo": "IAD"}
p.cloudflare_trace = lambda: dict(where)
config = p.load_config()


def go():
    """Return (names of the two closest servers, how many servers were measured)."""
    asked.clear()
    return [name for name, _ in p.speed_servers(config)[0][:2]], len(asked)


here[0] = (38.9, -77.2)            # near Washington
home, count = go()
check("first time: measure", count > 0)
check("first time: servers in Ashburn", all(name.startswith("Ashburn, ") for name in home), home)
equal("the choice is saved", json.loads(p.CONFIG_FILE.read_text(encoding="utf-8"))["servers"]["version"], p.VERSION)
equal("second time: use the saved servers", go(), (home, 0))

config["servers"]["version"] = "0"
equal("another version: measure again", go(), (home, count))
config["servers"]["time"] -= 31 * 86400
equal("after 31 days: measure again", go(), (home, count))

where["colo"], here[0], config["lock_servers"] = "DEN", CITIES["Denver"], True
equal("another place, locked: keep the servers", go(), (home, 0))
config["servers"]["version"] = "0"
equal("another version, locked: keep the servers", go(), (home, 0))
config["lock_servers"] = False
moved, count = go()
check("another place: measure again", count > 0 and not set(moved) & set(home), (moved, count))

p.cloudflare_trace = dict
equal("place unknown: measure all servers", go(), (moved, len(p.SERVERS)))
p.server_delay, config["servers"] = lambda url: None, {}
fixed = [name for name, _ in p.DOWNLOADS[:2]]
equal("nothing answers: fixed servers", go()[0], fixed)
p.server_delay = delay
p.PRIVATE_FILE.write_text(json.dumps({"servers": "fixed", "homelab": "http://example.com/file"}), encoding="utf-8")
equal("private file: fixed servers", go(), (fixed, 0))
equal("private file: homelab", p.private_homelab(), "http://example.com/file")
finish()
