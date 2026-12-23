"""Offline timeline semantics. All alterations happen on stopped disposable copies."""
import os
from pathlib import Path
import tempfile

from blackbox import START, ARG, call, record, private
from fixture import run, quiescent
from peer import encode


def fixture(home):
    run(home, "demo")
    original = run(home, "replay", "demo")
    other = run(home, "replay", "check")
    assert b"offline fork  no authority" in other and b"simulated" in other
    assert b"unknown" in other and b"blocked" not in other
    assert original == run(home, "replay", "1")
    diff = run(home, "diff", "1", "2")
    assert diff.startswith(b"> first change 4  request.tool  matched rows 3\n")
    assert b"publish" in diff and b"status" in diff
    assert b"same recorded projection" in run(home, "diff", "1", "1")
    for n in range(5):
        rewound = run(home, "rewind", f"demo@{n}")
        assert rewound.splitlines()[:-1] == original.splitlines()[:n+1]
    assert run(home, "fork", "1@5", status=1) == b""
    assert run(home, "rewind", "1@-1", status=1) == b""
    assert run(home, "fork", "demo@3", "--as", "check", "--next", "status").startswith(b"fixture  run 3")
    assert b"same recorded projection" in run(home, "diff", "2", "check")
    run(home, "fork", "3@4", "--next", "stop")
    assert b"same recorded projection" in run(home, "diff", "2", "4")
    run(home, "fork", "4@0")
    assert b"first change 1  end" in run(home, "diff", "5", "1")
    run(home, "fork", "1@1", "--next", "status")
    assert b"first change 2  request.tool" in run(home, "diff", "6", "1")
    run(home, "fork", "demo@0", "--next", "status")
    assert b"first change 1  request.tool" in run(home, "diff", "7", "1")
    assert original == run(home, "replay")
    with tempfile.TemporaryDirectory() as tmp:
        conn = quiescent(home, Path(tmp))
        try:
            assert conn.execute("SELECT count(*) FROM branches").fetchone() == (6,)
            assert conn.execute("SELECT count(*) FROM events WHERE run<>1").fetchone() == (0,)
            assert conn.execute("SELECT * FROM grants").fetchall() == [(1, 7, 1, 1, 3)]
            assert conn.execute("SELECT base FROM branches WHERE run=2").fetchone() == conn.execute(
                "SELECT node FROM events WHERE run=1 AND seq=3 AND phase=5").fetchone()
        finally:
            conn.close()
    for change in ("UPDATE branches SET parent=run WHERE run=2",
                   "UPDATE branches SET base='bad' WHERE run=2",
                   "UPDATE runs SET version=99 WHERE id=1",
                   "INSERT INTO grants VALUES(2,7,1,1,0)",
                   "UPDATE events SET node='bad' WHERE seq=1",
                   "UPDATE runs SET head='bad' WHERE id=2"):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / ".turnreel"
            copy.mkdir(mode=0o700)
            conn = quiescent(home, copy)
            conn.execute(change)
            conn.commit()
            conn.close()
            assert run(Path(tmp), "replay", "2", status=1) == b""
    print("PASS rewind, first/middle/last diff, equality, empty, nested branches, no grant or copied events, 6 corruptions")


def metadata(home):
    data = b"".join(map(encode, START + [call(9)]))
    record(home, "ok", data, True)
    record(home, "ok", data.replace(ARG.encode(), b"other-input"), True)
    record(home, "tool_error", data, True)
    diff = run(home, "diff", "1", "2")
    assert b"same recorded projection" in diff and b"exact comparison unavailable" in diff
    assert b"first change 4  outcome" in run(home, "diff", "1", "3")
    assert run(home, "fork", "1@3", "--next", "status", status=1) == b""
    assert b"original rows omitted 1" in run(home, "fork", "1@3", "--next", "stop")
    assert b"first change 4  end" in run(home, "diff", "1", "4")
    screen = run(home, "show", "2", "3")
    private(home, screen, diff)
    assert b"other-input" not in screen and b"payloads unavailable" in screen
    print("PASS metadata hidden difference, visible error, strict prefix, synthetic status refused")


if __name__ == "__main__":
    os.umask(0o077)
    for test in (fixture, metadata):
        with tempfile.TemporaryDirectory() as root:
            test(Path(root))
