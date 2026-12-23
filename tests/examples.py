"""Exercise the reviewed README's local, post-build examples on a fresh tape."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

doc = Path("README.md").read_text()
blocks = re.findall(r"```sh\n(.*?)```", doc, re.S)
expected, = re.findall(r"```text\n(.*?)```", doc, re.S)
assert len(blocks) == 4
os.umask(0o077)
with tempfile.TemporaryDirectory() as root:
    env = {"HOME": root, "TMPDIR": root, "PATH": "/usr/bin:/bin"}
    p = subprocess.run(["/bin/sh", "-ec", "umask 077\n" + "\n".join(blocks[1:])],
                       capture_output=True, env=env, timeout=25, check=True)
    assert p.stdout.count(expected.encode()) == 2
    assert p.stdout.endswith(b"  4  inspect [slot 1]    = ready\n")
    assert b"TURNREEL" in p.stdout and b"grant spent" in p.stdout
    print(p.stdout.decode(), end="")
    print("PASS README post-build example, exact diff and recorder output")
