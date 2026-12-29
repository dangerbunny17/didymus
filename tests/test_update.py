"""The update check. All version numbers come from VERSION in the program."""
import http.server
import re
import threading
from pathlib import Path

from common import check, equal, finish, program as p

page = {"body": b"", "status": 200}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(page["status"])
        self.end_headers()
        self.wfile.write(page["body"])

    def log_message(self, *_):
        pass


equal("update address is this repo's main branch", p.UPDATE_URL.split("/", 3)[3], "dangerbunny17/thirdseal/main/thirdseal.py")
server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
p.UPDATE_URL = f"http://127.0.0.1:{server.server_address[1]}/thirdseal.py"
source = Path(p.__file__).read_bytes()
major, minor = map(int, p.VERSION.split(".")[:2])


def answer(version):
    """What the program says when GitHub has this version. It serves the complete real file."""
    page["body"], count = re.subn(rb'(?m)^VERSION = "[^"]*"', b'VERSION = "%s"' % version.encode(), source)
    equal(f"the file has one VERSION line ({version})", count, 1)
    return p.check_update()


def newer(version):
    equal(f"{version} is newer than {p.VERSION}", answer(version),
          f"Version {version} is available. This is {p.VERSION}. Get it at {p.HOME_PAGE}")


def not_newer(version):
    equal(f"{version} is not newer than {p.VERSION}", answer(version),
          f"No update. This is version {p.VERSION}, and GitHub has {version}.")


page["body"] = source
equal("the file as it is", p.check_update(), f"No update. This is version {p.VERSION}, and GitHub has {p.VERSION}.")
newer(f"{major}.{minor + 1}")
newer(f"{major}.{minor}.1")
newer(f"{major + 1}.0")
not_newer(p.VERSION)
not_newer(f"{major - 1}.{minor + 5}")
if minor:
    not_newer(f"{major}.{minor - 1}")
p.VERSION = f"{major}.9"           # compare as numbers: .10 comes after .9
newer(f"{major}.10")
p.VERSION = f"{major}.10"
not_newer(f"{major}.9")

page["body"] = b"junk"
equal("no version in the file", p.check_update(), "Could not check for updates: no version number in the file")
page["status"] = 404
text = p.check_update()
check("file not found", text.startswith("Could not check for updates: ") and "404" in text, text)
server.shutdown()
server.server_close()
text = p.check_update()
check("no connection", text.startswith("Could not check for updates: "), text)
finish()
