"""First-run commands from the checkout root, using a fresh HOME each time."""
import os
from pathlib import Path
import subprocess
import tempfile

from blackbox import APP


def invoke(home, program, *args):
    return subprocess.run([program, *args], env={"HOME": str(home), "PATH": str(APP.parent)},
                          input=b"", capture_output=True, timeout=15, umask=0o077)


def usage(home):
    result = invoke(home, APP, "--help")
    assert result.returncode == 0 and not result.stderr
    text = result.stdout
    assert text.startswith(b"Usage: turnreel") and text.endswith(b"\n")
    for name in b"demo record replay rewind fork diff show frame verify".split():
        assert b"\n  " + name + b" " in text
    for option in ("-h", "help"):
        other = invoke(home, APP, option)
        assert other.returncode == 0 and other.stdout == text and not other.stderr
    for args in ((), ("private-invalid-input",), ("record",), ("diff",), ("diff", "1"), ("demo", "extra"),
                 ("record", "--", "dist/turnreel", "fixture")):
        bad = invoke(home, APP, *args)
        assert bad.returncode == 2 and not bad.stdout and bad.stderr == text
    assert not list(home.iterdir()) and str(home).encode() not in text
    print("PASS --help, -h, help, no args, invalid command and relative record refusal")


def demo(home):
    bare = invoke(home, APP.name, "demo")
    assert bare.returncode == 1 and not bare.stdout
    assert b"explicit path" in bare.stderr and b"./dist/turnreel demo" in bare.stderr
    assert str(home).encode() not in bare.stderr and not list(home.iterdir())
    program = os.path.relpath(APP)
    assert program == "dist/" + APP.name
    run = invoke(home, program, "demo")
    assert run.returncode == 0 and not run.stderr
    assert b"fixture observed 1 publish across 2 connections" in run.stdout
    assert b"first change 4  request.tool" in run.stdout and b"Proof.Proved" in run.stdout
    print("PASS bare PATH hint and explicit relative", program, "demo")


if __name__ == "__main__":
    for test in (usage, demo):
        with tempfile.TemporaryDirectory() as root:
            test(Path(root))
