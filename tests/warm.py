"""Frozen paired warm experiment. No latency threshold or outlier filtering."""
import json
import math
import os
from pathlib import Path
import random
import signal
import statistics
import subprocess
import sys
import tempfile
import time

from blackbox import APP, START, rpc
from peer import encode
from fixture import quiescent


def sample(i):
    obj = rpc("tools/call", i, name="inspect", arguments={"pad": ""})
    obj["params"]["arguments"]["pad"] = "A" * (1024 - len(encode(obj)))
    line = encode(obj)
    assert len(line) == 1024
    result = {"content": [{"type": "text", "text": "ready"}]}
    return line, encode({"jsonrpc": "2.0", "id": i, "result": result})


def percentiles(values):
    ordered = sorted(values)
    return [ordered[math.ceil(len(values) * p / 100) - 1] for p in (50, 95, 99)]


def deadline(*_):
    raise TimeoutError("session took over 180 seconds")


def session(arm, corpus):
    args = [APP, "fixture"] if arm == "direct" else [APP, "record", "--", APP, "fixture"]
    samples = []
    with tempfile.TemporaryDirectory() as home:
        proc = subprocess.Popen(args, env={"HOME": home}, cwd=home, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            signal.alarm(180)
            for obj in START:
                proc.stdin.write(encode(obj))
                proc.stdin.flush()
                if "id" in obj:
                    reply = json.loads(proc.stdout.readline())
                    assert reply["id"] == obj["id"] and "result" in reply
            for i, (request, expected) in enumerate(corpus):
                start = time.monotonic_ns()
                proc.stdin.write(request)
                proc.stdin.flush()
                actual = proc.stdout.readline()
                elapsed = time.monotonic_ns() - start
                assert actual == expected
                if i >= 100:
                    samples.append(elapsed)
            proc.stdin.close()
            assert proc.wait(timeout=12) == 0 and not proc.stdout.read()
            if arm == "wrapped":
                with tempfile.TemporaryDirectory() as stopped:
                    conn = quiescent(Path(home), Path(stopped))
                    try:
                        assert conn.execute("SELECT phase,count(*) FROM events WHERE method=4 "
                                            "GROUP BY phase ORDER BY phase").fetchall() == [(0,1100),(1,1100)]
                    finally:
                        conn.close()
        finally:
            signal.alarm(0)
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            proc.stdin.close()
            proc.stdout.close()
            proc.stderr.close()
    return samples


def main():
    os.umask(0o077)
    signal.signal(signal.SIGALRM, deadline)
    pairs = 1 if sys.argv[2:] == ["--smoke"] else 10
    corpus = [sample(i + 10) for i in range(1100)]
    pooled = {"direct": [], "wrapped": []}
    differences = []
    print("warm pairs", pairs, "request_bytes 1024 warmup 100 measured 1000, ns", flush=True)
    for i in range(pairs):
        quantiles = {}
        for arm in (reversed(pooled) if i % 2 else pooled):
            samples = session(arm, corpus)
            assert len(samples) == 1000
            pooled[arm].extend(samples)
            quantiles[arm] = percentiles(samples)
            print("samples_ns", i, arm, *samples)
            print("session_ns", i, arm, *quantiles[arm], flush=True)
        differences.append(quantiles["wrapped"][1] - quantiles["direct"][1])
    for arm, values in pooled.items():
        print("pooled_ns", arm, *percentiles(values))
    print("delta_ns p50 p95 p99", *(a - b for a, b in zip(
        percentiles(pooled["wrapped"]), percentiles(pooled["direct"]))))
    print("session_p95_deltas_ns", *differences)
    if pairs == 10:
        rng = random.Random(20261223)
        dist = sorted(statistics.median(rng.choices(differences, k=pairs)) for _ in range(10000))
        print("median_session_delta_p95_ns", statistics.median(differences),
              "paired_bootstrap_95", dist[249], dist[9749])


if __name__ == "__main__":
    main()
