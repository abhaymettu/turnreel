"""A real client, independent SQLite oracle and offline fixture checks."""
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import subprocess
import tempfile

from blackbox import APP, START, check, private, replay, rpc
from peer import encode


def run(home, *args, data=b"", status=0, mask=0o077):
    p = subprocess.run([APP, *args], input=data, cwd=home, env={"HOME": str(home)},
                       capture_output=True, timeout=15, umask=mask)
    check(p.returncode == status, f"unexpected status {p.returncode} for {args[0]}")
    return p.stdout


def quiescent(home, copy):
    db = home / ".turnreel" / "tape.db"
    for path in (db, Path(str(db) + "-wal")):
        if path.exists():
            shutil.copyfile(path, copy / path.name)
    conn = sqlite3.connect(copy / db.name)
    check(conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "bad copy")
    check(conn.execute("PRAGMA foreign_key_check").fetchall() == [], "foreign keys")
    return conn


def check_demo(home):
    output = run(home, "demo")
    private(home, output)
    first = replay(home)
    check(output.startswith(first + b"  fixture observed 1 publish across 2 connections\n"), "demo")
    for part in (b"fork 1@3 -> 2", b"first change 4  request.tool", b"status    revision 7",
                 b"Proof.Proved exhausted=true", b"mutant=refund failure=one_shot", b"bt1_"):
        check(part in output, "demo missing a stage")
    check(b"? outcome unknown   grant spent" in first and b"x blocked   already spent" in first,
          "grant status")
    check(first == run(home, "replay", "1"), "offline projection")
    with tempfile.TemporaryDirectory() as temp:
        copy = Path(temp) / ".turnreel"
        copy.mkdir(mode=0o700)
        conn = quiescent(home, copy)
        try:
            rows = conn.execute("SELECT seq,phase,method,slot,label,repeats,prior,node "
                                "FROM events WHERE run=1 ORDER BY seq,phase").fetchall()
            check([r[:3] for r in rows] == [(1, 0, 6), (1, 1, 6), (2, 0, 7), (2, 1, 7),
                                           (3, 0, 8), (3, 5, 8), (4, 4, 8)], "event order")
            check(conn.execute("SELECT * FROM grants").fetchall() == [(1, 7, 1, 1, 3)], "grant")
            head = ""
            for seq, phase, method, slot, label, repeats, prior, node in rows:
                check(prior == head, "predecessor")
                material = (b"turnreel-v1" + struct.pack(">Q", len(prior)) + prior.encode()
                            + struct.pack(">5Q", seq, phase, method, slot, len(label))
                            + label.encode() + struct.pack(">Q", repeats))
                head = hashlib.sha256(material).hexdigest()
                check(head == node, "content address")
            check(conn.execute("SELECT head FROM runs WHERE id=1").fetchall() == [(head,)], "run head")
            conn.execute("UPDATE grants SET spent=0")
            conn.commit()
        finally:
            conn.close()
        check(run(Path(temp), "replay", status=1) == b"", "refunded grant replayed")
    print("PASS demo, independent SQLite grant, 7 node hashes, altered grant refused", head)


def check_peer(home):
    frames = START + [rpc("tools/call", 3, name="inspect", arguments={}),
                      rpc("tools/call", 4, name="prepare", arguments={"revision": 7})]
    data = b"".join(map(encode, frames))
    direct = run(home, "fixture", data=data)
    wrapped = run(home, "record", "--", APP, "fixture", data=data)
    check(direct == wrapped and len(wrapped.splitlines()) == 4, "native parity")
    check(b"inspect" in replay(home) and b"prepare" in replay(home), "missing calls")
    for revision, slot, status in ((7, 1, 42), (8, 1, 1), (7, 2, 1)):
        request = rpc("tools/call", 5, name="publish", arguments={"revision": revision, "slot": slot})
        check(run(home, "fixture", data=data + encode(request), status=status) == direct, "drop")
    print("PASS native direct/wrapped parity, observed publish exit 42, wrong revision and slot refused")


def privacy(home):
    root = home / ".turnreel"
    run(home, "demo", mask=0o022, status=1)
    check(not list(home.iterdir()), "left a directory or probe under unsafe mask")
    root.mkdir(mode=0o700)
    run(home, "demo", mask=0o022, status=1)
    check(root.is_dir() and not list(root.iterdir()), "changed an existing directory")
    print("PASS umask 022 left fresh HOME empty and preserved existing directory")
    root.chmod(0o755)
    run(home, "demo", status=1)
    root.chmod(0o700)
    (root / "tape.db-wal").symlink_to(home / "absent")
    run(home, "demo", status=1)
    check(not (home / "absent").exists(), "linked sidecar followed")
    print("PASS permissive mask, shared directory and symlinked sidecar refused")


if __name__ == "__main__":
    os.umask(0o077)
    for test in (check_demo, check_peer, privacy):
        with tempfile.TemporaryDirectory() as directory:
            test(Path(directory))
