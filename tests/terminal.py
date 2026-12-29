"""A small terminal: normal screen, scroll history, second screen and resize. Linux and macOS only."""
import codecs
import fcntl
import json
import os
import pty
import re
import select
import signal
import struct
import sys
import tempfile
import termios
import time
from pathlib import Path

START = str(Path(__file__).resolve().parent / "start_program.py")
UP, DOWN, ENTER, CTRL_C = b"\x1b[A", b"\x1b[B", b"\n", b"\x03"


class Terminal:
    def __init__(self, columns=104, lines=52, folder=None, arguments=(), transfer_seconds=0):
        self.columns, self.lines = columns, lines
        self.folder = folder or tempfile.mkdtemp(prefix="thirdseal-test-")
        self.history, self.waiting = [], ""
        self.normal, self.second = [[] for _ in range(lines)], [[] for _ in range(lines)]
        self.on_second, self.saved, self.y, self.x = False, (0, 0), 0, 0
        self.decoder = codecs.getincrementaldecoder("utf-8")("replace")   # a read can end inside a character
        self.wrapped = 0            # characters that did not fit on their line
        self.code = None
        self.process, self.file = pty.fork()
        if self.process == 0:
            os.environ.update(THIRDSEAL_DIR=self.folder, TEST_TRANSFER_SECONDS=str(transfer_seconds),
                              TERM="xterm-256color", PYTHONUTF8="1")
            for key in ("COLUMNS", "LINES", "NO_COLOR"):
                os.environ.pop(key, None)
            time.sleep(0.3)         # the parent sets the window size first
            os.execv(sys.executable, [sys.executable, START, *arguments])
        self._set_size()

    def _set_size(self):
        fcntl.ioctl(self.file, termios.TIOCSWINSZ, struct.pack("HHHH", self.lines, self.columns, 0, 0))

    def resize(self, columns, lines):
        # A real terminal cuts long lines on the second screen, and splits them on the normal screen.
        self.second[:] = [line[:columns] for line in self.second]
        split, y = [], self.y
        for number, line in enumerate(self.normal):
            parts = [line[i:i + columns] for i in range(0, max(1, len("".join(line).rstrip())), columns)]
            if number < self.y and not self.on_second:
                y += len(parts) - 1
            split += parts
        while len(split) > len(self.normal) and not split[-1]:
            split.pop()
        self.y = max(0, y - max(0, len(split) - len(self.normal)))
        self.normal[:] = split
        for screen in (self.normal, self.second):
            while len(screen) < lines:
                screen.append([])
            while len(screen) > lines:
                gone = screen.pop(0)
                if screen is self.normal:
                    self.history.append("".join(gone))
        self.columns, self.lines, self.y = columns, lines, min(self.y, lines - 1)
        self._set_size()

    # ---- what the user sees
    def _screen(self):
        return self.second if self.on_second else self.normal

    def text(self):
        return "\n".join("".join(line).rstrip() for line in self._screen())

    def broken(self):
        """The lines on the screen that start or end with the side of a box, but not both."""
        lines = [line.strip() for line in self.text().splitlines() if line.strip()]
        return [line for line in lines if (line[0] in "│┌└├║╔╚") != (line[-1] in "│┐┘┤║╗╝")]

    def scrollback(self):
        """The scroll history and the normal screen: what stays after the program closes."""
        return "\n".join(self.history + ["".join(line).rstrip() for line in self.normal])

    # ---- output of the program
    def _new_line(self):
        if self.y < self.lines - 1:
            self.y += 1
            return
        gone = self._screen().pop(0)
        self._screen().append([])
        if not self.on_second:
            self.history.append("".join(gone))

    def _command(self, private, number, letter):
        screen, value = self._screen(), int(number) if number.isdigit() else 0
        if private and value == 1049:
            if letter == "h" and not self.on_second:
                self.saved, self.on_second = (self.y, self.x), True
                self.second[:] = [[] for _ in range(self.lines)]
            elif letter == "l" and self.on_second:
                self.on_second, (self.y, self.x) = False, self.saved
                self.y = min(self.y, self.lines - 1)
        elif letter == "H":
            self.y = self.x = 0
        elif letter == "J":
            screen[self.y] = screen[self.y][:self.x]
            for line in range(self.y + 1, self.lines):
                screen[line] = []
        elif letter == "K":
            screen[self.y] = screen[self.y][:self.x]
        elif letter == "A":
            self.y = max(0, self.y - max(1, value))

    def _feed(self, text):
        text, place = self.waiting + text, 0
        while place < len(text):
            letter = text[place]
            if letter == "\x1b":
                match = re.match(r"\x1b\[(\??)([0-9;]*)([A-Za-z])", text[place:])
                if match:
                    self._command(*match.groups())
                    place += match.end()
                    continue
                if len(text) - place < 20:
                    break           # the rest of the code comes later
            elif letter == "\r":
                self.x = 0
            elif letter == "\n":
                self._new_line()
            elif letter >= " ":
                if self.x >= self.columns:
                    self.wrapped += 1
                    self.x = 0
                    self._new_line()
                line = self._screen()[self.y]
                line += [" "] * (self.x + 1 - len(line))
                line[self.x] = letter
                self.x += 1
            place += 1
        self.waiting = text[place:]

    def wait(self, pattern=None, seconds=20):
        """Read until the screen has the pattern and the program is quiet. Return True if it came."""
        end = time.time() + seconds
        while time.time() < end:
            if select.select([self.file], [], [], 0.4)[0]:
                try:
                    data = os.read(self.file, 65536)
                except OSError:     # Linux: the program closed
                    data = b""
                if not data:
                    return pattern is None or bool(re.search(pattern, self.text(), re.M))
                self._feed(self.decoder.decode(data))
            elif pattern is None or re.search(pattern, self.text(), re.M):
                return True
        return False

    # ---- the user
    def press(self, keys, pattern=None, seconds=20):
        os.write(self.file, keys if isinstance(keys, bytes) else keys.encode())
        return self.wait(pattern, seconds)

    def closed(self, seconds=8):
        """Wait for the program to close. Return its exit code, or None if it still runs."""
        end = time.time() + seconds
        while self.code is None and time.time() < end:
            self.wait(seconds=0.5)
            done, status = os.waitpid(self.process, os.WNOHANG)
            if done:
                self.code = os.WEXITSTATUS(status) if os.WIFEXITED(status) else -os.WTERMSIG(status)
        if self.code is None:
            os.kill(self.process, signal.SIGKILL)
            os.waitpid(self.process, 0)
        return self.code

    def config(self):
        return json.loads((Path(self.folder) / "config.json").read_text(encoding="utf-8"))
