"""Measure process start to first reply with the same native child in both arms."""
import argparse
import json
import math
import os
from pathlib import Path
import selectors
import subprocess
import tempfile
import time

from peer import VERSION, encode

INIT = encode({"jsonrpc": "2.0", "method": "initialize", "id": 1,
               "params": {"protocolVersion": VERSION, "capabilities": {},
                          "clientInfo": {"name": "bench", "version": "1"}}})


def first_reply(binary, child):
    with tempfile.TemporaryDirectory() as home:
        env = {"HOME": home, "PATH": "/usr/bin:/bin"}
        argv = [binary, "record", "--", child, "fixture"]
        with selectors.DefaultSelector() as ready:
            start = time.monotonic_ns()
            proc = subprocess.Popen(argv, env=env, cwd=home, stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            try:
                ready.register(proc.stdout, selectors.EVENT_READ)
                proc.stdin.write(INIT)
                proc.stdin.flush()
                raw = bytearray()
                while b"\n" not in raw:
                    remaining = 12 - (time.monotonic_ns() - start) / 1e9
                    if remaining <= 0 or not ready.select(remaining):
                        raise TimeoutError("first reply")
                    chunk = os.read(proc.stdout.fileno(), 4096)
                    if not chunk or len(raw) + len(chunk) > 1048576:
                        raise ValueError("missing or oversized response")
                    raw.extend(chunk)
                duration = time.monotonic_ns() - start
                obj = json.loads(raw)
                if (obj.get("jsonrpc") != "2.0" or type(obj.get("id")) is not int
                        or obj["id"] != 1 or obj["result"]["protocolVersion"] != VERSION):
                    raise ValueError("bad initialize result")
                proc.stdin.close()
                if proc.wait(timeout=12) != 0:
                    raise ValueError("unclean shutdown")
                return duration
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                proc.stdin.close()
                proc.stdout.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=Path)
    parser.add_argument("size", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    arms = {"release": args.release.resolve(strict=True), "z": args.size.resolve(strict=True)}
    samples = {key: [] for key in arms}
    for pair in range(100):
        for key in (reversed(arms) if pair % 2 else arms):
            value = first_reply(arms[key], arms["release"])
            print(f"first_reply_ns {pair} {key} {value}", flush=True)
            samples[key].append(value)
    for key, values in samples.items():
        ordered = sorted(values)
        print(key, "bytes", arms[key].stat().st_size, "first_reply_ms p50 p95 p99",
              *(round(ordered[math.ceil(q * len(ordered)) - 1] / 1e6, 3)
                for q in (0.50, 0.95, 0.99)))


if __name__ == "__main__":
    main()
