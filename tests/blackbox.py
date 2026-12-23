"""Independent client and process-kill tests. Requires only the Python stdlib."""
import base64
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time

from peer import ERROR_MARKER, PUBLIC, RESPONSE_MARKER, STDERR_MARKER, TOOLS, VERSION, encode, reply

APP = Path(sys.argv[1]).resolve(strict=True)
PEER = Path(__file__).with_name("peer.py").resolve(strict=True)
ARG = "argument-private-94127"
ENV = "environment-private-43431"
ID = "id-private-25341"
MARKERS = [ARG, ENV, ID, RESPONSE_MARKER, STDERR_MARKER, ERROR_MARKER, *TOOLS[2:]]


def rpc(method, ident=None, **params):
    obj = {"jsonrpc": "2.0", "method": method}
    if ident is not None:
        obj["id"] = ident
    if params:
        obj["params"] = params
    return obj


START = [rpc("initialize", 1, protocolVersion=VERSION, capabilities={},
             clientInfo={"name": "client", "version": "1"}),
         rpc("notifications/initialized"), rpc("tools/list", "1")]


def call(ident, name=PUBLIC):
    return rpc("tools/call", ident, name=name, arguments={"query": ARG, "utf": "é"})


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def private(home, *outputs):
    files = [p for p in home.rglob("*") if p.is_file()]
    check(files, "missing recording")
    for p in files:
        check(not p.is_symlink() and not p.stat().st_mode & 0o077, "unsafe recording mode")
    for raw in (*outputs, *(p.read_bytes() for p in files)):
        for word in MARKERS:
            for needle in (word.encode(), base64.b64encode(word.encode()),
                           json.dumps(word)[1:-1].encode(), word.encode().hex().encode()):
                check(needle not in raw, "private marker escaped")


def record(home, mode, data, ok):
    command = [APP, "record", "--", sys.executable, "-IB", PEER, mode]
    env = {"HOME": str(home), "TURNREEL_TEST_PRIVATE": ENV}
    result = subprocess.run(command, cwd=home, env=env, input=data, capture_output=True,
                            timeout=15)
    check((result.returncode == 0) == ok, "unexpected relay exit")
    private(home, result.stderr)
    return result.stdout


def replay(home):
    result = subprocess.run([APP, "replay", "latest"], cwd=home, env={"HOME": str(home)},
                            capture_output=True, timeout=10, check=True)
    private(home, result.stdout, result.stderr)
    return result.stdout


def transcript(mode):
    with tempfile.TemporaryDirectory() as root:
        home = Path(root)
        frames = START + [call(2), call(ID), call(3), call(4, TOOLS[1]),
                          call(5, TOOLS[2]), call(6, TOOLS[3]), rpc("ping", 7)]
        data = b"".join(map(encode, frames))
        direct = subprocess.run([sys.executable, "-IB", PEER, mode], input=data,
                                cwd=home, env={}, capture_output=True, check=True, timeout=10)
        actual = record(home, mode, data, True)
        check(actual == direct.stdout, "wire parity")
        first = replay(home)
        check(first == replay(home), "unstable replay")
        for name in (PUBLIC, TOOLS[1], "unknown_tool"):
            check(name.encode() in first, "missing tool projection")
        check(b"possible loop x3" in first, "repeat count")
        result = {"ok": b"= ready", "tool_error": b"! tool error", "rpc_error": b"! RPC error"}[mode]
        check(PUBLIC.encode() + b" [slot 1]    " + result in first, "result class")
        print("PASS transcript", mode)


def malformed():
    prefix = b"".join(map(encode, START))
    expected = b"".join(encode(r) for f in START if (r := reply(f, "ok")) is not None)
    valid = encode(call(9))
    cases = [
        encode(call("1")), encode(call(1)), valid[:-1], b"[]\n", b"{}\n",
        valid.replace(b'"query":', b'"qu\\u0065ry":false,"query":'),
        valid.replace(b'"id":9', b'"id":null'), valid.replace(b'"id":9', b'"id":1.5'),
        valid.replace(b'"id":9', b'"id":01'), valid.replace(ARG.encode(), b"\xff"),
        valid.replace(ARG.encode(), b"A" * (1048578 - len(valid) + len(ARG))),
        valid.replace(ARG.encode(), b"A" * 1048576),
        valid.replace(b'"id":9', b'"id":"' + b"a" * 129 + b'"'),
        valid.replace(b'"id":9', b'"id":9,"result":{}'),
        valid.replace(b'"arguments":', b'"task":{},"arguments":'),
        valid.replace(b'"query":', b'"deep":' + b'[' * 33 + b'0' + b']' * 33 + b',"query":'),
        encode(rpc("notifications/initialized")),
        encode(rpc("tools/call", 8, name="undiscovered", arguments={})),
        encode(rpc("tools/call", 8, name=PUBLIC, arguments=[])),
        encode(rpc("tools/list", 8, cursor="page")),
        encode(rpc("other", 8)),
    ]
    for bad in cases:
        with tempfile.TemporaryDirectory() as root:
            check(record(Path(root), "ok", prefix + bad, False) == expected, "bad frame passed")
    with tempfile.TemporaryDirectory() as root:
        check(record(Path(root), "mismatch", prefix + valid, False) == expected, "wrong ID type")
    print("PASS malformed", len(cases), "and mismatched reply")


def framing():
    # Put the multi-byte scalar at a read boundary, then hit the exact line limit.
    valid = encode(call(9))
    data = b"".join(map(encode, START))
    large = valid.replace(ARG.encode(), b"B" * (1048577 - len(valid) + len(ARG)))
    check(len(large) == 1048577, "bad limit fixture")
    with tempfile.TemporaryDirectory() as root:
        stream = (data + large).replace(b"\n", b"\r\n")
        expected = b"".join(encode(r) for f in START + [call(9)] if (r := reply(f, "ok")) is not None)
        check(record(Path(root), "ok", stream, True) == expected, "CRLF or frame limit")
    with tempfile.TemporaryDirectory() as root:
        with subprocess.Popen([APP, "record", "--", sys.executable, "-IB", PEER, "split"],
                              env={"HOME": root}, cwd=root, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            raw = data + valid
            at = raw.index("é".encode()) + 1
            proc.stdin.write(raw[:at])
            proc.stdin.flush()
            time.sleep(0.04)
            actual, err = proc.communicate(raw[at:], timeout=15)
            check(proc.returncode == 0 and actual == expected, "split UTF8/reply")
            private(Path(root), err)
    print("PASS exact 1 MiB, CRLF, split UTF-8 request and fragmented replies")


def crash():
    with tempfile.TemporaryDirectory() as root:
        home = Path(root)
        marker = home / "ready"
        proc = subprocess.Popen([APP, "record", "--", sys.executable, "-IB", PEER, "stall", marker],
                                env={"HOME": root}, cwd=home, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                start_new_session=True)
        try:
            proc.stdin.write(b"".join(map(encode, START + [call(2)])))
            proc.stdin.flush()
            deadline = time.monotonic() + 8
            while not marker.exists() and time.monotonic() < deadline and proc.poll() is None:
                time.sleep(0.01)
            check(marker.exists() and proc.poll() is None, "no dispatch observed before kill")
            check(any(home.rglob("*-wal")), "no live WAL")
            private(home)
            proc.kill()
            check(proc.wait(timeout=3) == -signal.SIGKILL, "kill failed")
        finally:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            _, stderr = proc.communicate(timeout=3)
        private(home, stderr)
        # Copy a stopped database and its WAL into a private directory without
        # the advisory shared-memory index. Never hand the original to sqlite3.
        wals = list(home.rglob("*-wal"))
        check(len(wals) == 1, "missing or ambiguous crash WAL")
        db = Path(str(wals[0])[:-4])
        with tempfile.TemporaryDirectory() as copy:
            for src in (db, wals[0]):
                (Path(copy) / src.name).write_bytes(src.read_bytes())
            conn = sqlite3.connect(Path(copy) / db.name)
            try:
                check(conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "integrity")
                check(conn.execute("PRAGMA foreign_key_check").fetchall() == [], "orphaned row")
            finally:
                conn.close()
        rendered = replay(home)
        check(PUBLIC.encode() in rendered and b"unknown" in rendered, "missing dangling intent")
        check(rendered == replay(home), "reopen changed projection")
        print("PASS SIGKILL after dispatch, live WAL, SQLite integrity and unknown outcome")


if __name__ == "__main__":
    os.umask(0o077)
    for behavior in ("ok", "rpc_error", "tool_error"):
        transcript(behavior)
    malformed()
    framing()
    crash()
