"""Exact bytes from the monochrome TestApp, including empty rows."""
import os
from pathlib import Path
import tempfile

from fixture import run

GOLDEN = b""" TURNREEL   A 1 / B 2   4/4
 first change 4  request.tool
   1  = ready  inspect
   2  = ready  prepare v7
   3  ? unknown  publish v7
>* 4  x blocked  publish v7
 node d8e3756c7c~  grant spent
 B  ~ simulated  status v7
 j/k move  [ back  g spent  d diff
 f fork preview   q quit"""


def frame(home, keys, w=80, h=24):
    return run(home, "frame", "1", "2", str(w), str(h), keys)


if __name__ == "__main__":
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as root:
        home = Path(root)
        run(home, "demo")
        for w, h in [(40, 12), (80, 24), (120, 40)]:
            raw = frame(home, "d", w, h)
            assert raw == GOLDEN + b"\n" * (h - 10), (w, h, raw)
            print("PASS exact monochrome frame", w, h)
        print(GOLDEN.decode())
        assert frame(home, "") == run(home, "show", "demo", "check")
        assert frame(home, "d[") == frame(home, "g") == frame(home, "jj")
        assert frame(home, "dj") == frame(home, "d")
        assert frame(home, "qj") == frame(home, "k")
        assert b"Fork 3 + status? Enter saves" in frame(home, "gf")
        assert b"Resize" in frame(home, "", 30, 8)
        assert run(home, "replay", "3", status=1) == b""
        print("PASS non-TTY, navigation, no fork from headless preview")
