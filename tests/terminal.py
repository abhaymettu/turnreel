"""Test the actual terminal runtime on a private PTY, without a desktop."""
import fcntl
import os
from pathlib import Path
import pty
import select
import signal
import struct
import subprocess
import tempfile
import termios
import time

from blackbox import APP
from fixture import run


def size(fd, rows, cols):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


def receive(fd, wanted):
    limit = time.monotonic() + 8
    data = bytearray()
    while wanted not in data:
        delay = limit - time.monotonic()
        if delay <= 0 or not select.select([fd], [], [], delay)[0]:
            raise RuntimeError((wanted, bytes(data[-500:])))
        block = os.read(fd, 16384)
        if not block:
            raise EOFError(wanted)
        data.extend(block)
    return data


def cycle(home, end):
    master, slave = pty.openpty()
    try:
        size(slave, 24, 80)
        attrs = termios.tcgetattr(slave)
        env = {"HOME": str(home), "TERM": "xterm-256color", "NO_COLOR": "1"}
        p = subprocess.Popen([APP, "show", "1", "2"], env=env, cwd=home, stdin=slave,
                             stdout=slave, stderr=slave, start_new_session=True)
        try:
            first = receive(master, b"TURNREEL")
            assert b"38;2;" not in first
            size(slave, 8, 32)
            p.send_signal(signal.SIGWINCH)
            receive(master, b"Resize")
            size(slave, 12, 40)
            p.send_signal(signal.SIGWINCH)
            receive(master, b"TURNREEL")
            os.write(master, b"g")
            receive(master, b"spent")
            os.write(master, b"f")
            receive(master, b"Enter")
            os.write(master, end)
            if end == b"\r":
                receive(master, b"offline fork 3")
            assert p.wait(timeout=8) == 0
            # On Darwin restoring ICANON sets PENDIN until the next input.
            # Exercise cooked input, then require every termios bit to match.
            os.write(master, b"restored\n")
            assert select.select([slave], [], [], 2)[0]
            assert os.read(slave, 256) == b"restored\n"
            assert termios.tcgetattr(slave) == attrs
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    finally:
        os.close(slave)
        os.close(master)


if __name__ == "__main__":
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as root:
        home = Path(root)
        run(home, "demo")
        for end in (b"q", b"\x03", b"\r"):
            cycle(home, end)
        assert b"same recorded projection" in run(home, "diff", "2", "3")
        assert run(home, "replay", "4", status=1) == b""
        print("PASS PTY resized twice, quit, Ctrl-C and Enter, terminal restored, one fork after confirmation")
