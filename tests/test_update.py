"""The update check. All version numbers come from VERSION in the program."""
import http.server
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from common import check, equal, finish, program as p

page = {"body": b"", "status": 200}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(page["status"])
        if page["status"] == 302:
            self.send_header("Location", "/other")
        self.end_headers()
        self.wfile.write(page["body"])

    def log_message(self, *_):
        pass


equal("update address is this repo's main branch", p.UPDATE_URL.split("/", 3)[3], "dangerbunny17/didymus/main/didymus.py")
server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
p.UPDATE_URL = f"http://127.0.0.1:{server.server_address[1]}/didymus.py"
source = Path(p.__file__).read_bytes()
p_folder = Path(p.__file__).resolve().parent
major, minor, fix = map(int, p.VERSION.split("."))
CURRENT = p.VERSION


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
newer(f"{major}.{minor}.{fix + 1}")
newer(f"{major}.{minor + 1}.0")
newer(f"{major + 1}.0.0")
not_newer(p.VERSION)
not_newer(f"{major - 1}.{minor + 5}.0")
not_newer(f"{major}.{minor}")      # versions before 5.0.1 had two parts
p.VERSION = f"{major}.9.0"         # compare as numbers: .10 comes after .9
newer(f"{major}.10.0")
p.VERSION = f"{major}.10.0"
not_newer(f"{major}.9.9")
p.VERSION = CURRENT

# ---- the changelog
equal("CHANGES starts with this version", next(iter(p.CHANGES)), p.VERSION)
NEXT = f"{major}.{minor + 1}.0"
new_file = re.sub(rb'(?m)^VERSION = "[^"]*"', b'VERSION = "%s"' % NEXT.encode(), source).replace(
    b"CHANGES = {", b'CHANGES = {\n    "%s": "Something \\x1b[31mnew",' % NEXT.encode(), 1)
equal("only newer changes, without control characters", p.changes(new_file), [(NEXT, "Something [31mnew")])
for name, text in (("no list", b"x"), ("code in the list", b"CHANGES = {\n'9.9': exit(),\n}")):
    equal(f"changes: {name}", p.changes(text), [])

# ---- the question when the program opens
page["body"], asked, reply, real_install = new_file, [], [1], p.install_update


def choose(title, items, note="", **_):
    asked.append(note)
    return reply[0]


p.choose, p.restart = choose, lambda: asked.append("restart")
p.install_update = lambda version, _: asked.append(f"install {version}") or ""


def opens(name, expected, **config):
    """Open the program with these settings. Return the settings after."""
    asked.clear()
    p.save_config({"devices": {}, **config})
    p.update_on_start()
    equal(name, len(asked), expected)
    return p.load_config()


today = time.strftime("%Y-%m-%d")
after = opens("a new version: one question", 1)
check("it shows the change", NEXT in asked[0] and "Something" in asked[0], asked)
equal("not now: saved", after.get("update_later"), [NEXT, today])
opens("not now: quiet today", 0, update_later=[NEXT, today])
opens("not now: asks the next day", 1, update_later=[NEXT, "2020-01-01"])
opens("not now, then a newer version: asks", 1, update_later=[p.VERSION, today])
opens("a check earlier today does not stop it", 1, update_day=today)
opens("turned off", 0, ask_updates=False)
reply[0] = 2
after = opens("skip", 1)
opens("a skipped version stays quiet", 0, skip_version=after["skip_version"])
opens("the version after a skipped one", 1, skip_version=p.VERSION)
reply[0] = 0
opens("update: ask, install, restart", 3)
page["body"] = source
opens("no new version: silent", 0)
page["body"] = b"junk"
opens("a bad answer: silent", 0)

# ---- the update itself
p.install_update = real_install
folder = Path(tempfile.mkdtemp(prefix="didymus-test-"))
copy = folder / "didymus.py"
p.__file__ = str(copy)
for name, body, works in (("damaged", new_file[:len(new_file) // 2], False), ("old", source, False), ("good", new_file, True)):
    copy.write_bytes(source)
    error = p.install_update(NEXT, body)
    equal(f"{name} file: result", (error == "", copy.read_bytes() == new_file), (works, works))
    equal(f"{name} file: nothing left", [f.name for f in folder.glob("*.py")], ["didymus.py"])

(folder / "child.py").write_text("import sys; print('child', sys.argv[1:]); sys.exit(7)")
done = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv.pop(1)); import didymus; "
                       "didymus.__file__ = sys.argv.pop(1); didymus.restart()", str(p_folder), str(folder / "child.py"),
                       "--settings"], stdout=subprocess.PIPE)
equal("restart: same arguments, and its exit code", (done.stdout.strip(), done.returncode), (b"child ['--settings']", 7))

if shutil.which("git"):
    def git(where, *words):
        subprocess.run(["git", "-C", str(where), "-c", "user.name=test", "-c", "user.email=test@example.com",
                        "-c", "core.autocrlf=false", *words], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    origin, clone = folder / "dangerbunny17" / "didymus", folder / "clone"
    origin.mkdir(parents=True)
    git(origin, "init")
    (origin / "didymus.py").write_bytes(source)
    git(origin, "add", ".")
    git(origin, "commit", "-m", "old")
    here, fake = os.getcwd(), folder / ("git.exe" if os.name == "nt" else "git")
    fake.write_bytes(b"")
    os.chdir(str(folder))
    os.environ["PATH"] = os.pathsep.join([".", str(folder), os.environ["PATH"]])
    check("git in the current folder is not used", Path(p.find_git()).parent.resolve() != folder.resolve(), p.find_git())
    os.chdir(here)
    fake.unlink()
    git(folder, "clone", origin.as_posix(), str(clone))
    (origin / "didymus.py").write_bytes(new_file)
    git(origin, "commit", "-am", "new")
    p.__file__ = str(clone / "didymus.py")
    (clone / "didymus.py").write_bytes(source + b"# mine\n")
    check("clone: changed files are kept", p.install_update(NEXT, new_file).startswith("Not updated")
          and (clone / "didymus.py").read_bytes().endswith(b"# mine\n"))
    git(clone, "checkout", "didymus.py")
    equal("clone: git pull", p.install_update(NEXT, new_file), "")
    check("clone: new version, clean", f'VERSION = "{NEXT}"'.encode() in (clone / "didymus.py").read_bytes() and
          not subprocess.run(["git", "-C", str(clone), "status", "-s"], stdout=subprocess.PIPE).stdout)

page["body"] = b"junk"
equal("no version in the file", p.check_update(), "Could not check for updates: no version number in the file")
page["status"] = 302
check("a redirect is refused", "too many redirects" in p.check_update(), p.check_update())
page["status"] = 404
text = p.check_update()
check("file not found", text.startswith("Could not check for updates: ") and "404" in text, text)
server.shutdown()
server.server_close()
text = p.check_update()
check("no connection", text.startswith("Could not check for updates: "), text)
finish()
