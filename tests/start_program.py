"""Start the program as a user does, but on the fake network. The terminal tests run this file."""
import os
import sys

from common import program
import fake_network

fake_network.install(float(os.environ.get("TEST_TRANSFER_SECONDS", "0")))
try:
    sys.exit(program.start())
except (KeyboardInterrupt, EOFError):       # the same as the end of thirdseal.py
    print()
