#!/bin/sh
# From the workspace root, under one foreground build slot on Darwin.
set -eu
umask 077
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
date
uname -smr
sw_vers
clang --version
blood --version
git rev-parse HEAD 'HEAD^{tree}'
git status --porcelain
shasum -a 256 package.lock kernel/main.blood
blood check --all-errors
mkdir -p dist
blood build proofcli.main --release -o ./dist/witness
./dist/witness > "$scratch/proof"
cat "$scratch/proof"
token=$(awk '/^mutant=refund / {print $NF}' "$scratch/proof")
test -n "$token"
./dist/witness replay "$token"
if ./dist/witness replay "${token%_*}_9"; then exit 1; fi
echo 'PASS standalone witness and invalid final action refused'
blood build app.main --release -o ./dist/turnreel
blood build app.main --release --opt z -o ./dist/turnreel-z
for binary in ./dist/turnreel ./dist/turnreel-z; do
    file "$binary"
    otool -L "$binary"
    shasum -a 256 "$binary"
    strip -x -o "$scratch/stripped" "$binary"
    echo "bytes original and strip -x"
    wc -c "$binary" "$scratch/stripped"
    python3 -B tests/fixture.py "$binary"
    python3 -B tests/blackbox.py "$binary"
done
HOME="$scratch" ./dist/turnreel demo
HOME="$scratch" ./dist/turnreel replay latest
uptime
HOME="$scratch" ./dist/turnreel bench-wal > "$scratch/samples"
cat "$scratch/samples"
python3 -IB - "$scratch/samples" <<'PY'
import sys
with open(sys.argv[1]) as source:
    settings, *rows = source.read().splitlines()
assert settings.startswith("wal FULL foreign_keys=1")
assert len(rows) == 200
for phase in (0, 1):
    values = sorted(int(line.split()[2]) for line in rows if line.startswith(f"commit_ns {phase} "))
    assert len(values) == 100 and values[0] > 0
    print("release COMMIT ns phase", phase, "p50 p95 p99", *(values[i] for i in (49, 94, 98)))
PY
uptime
python3 -B tests/baseline.py ./dist/turnreel ./dist/turnreel-z
uptime
echo 'PASS Round 1 Mac checks'
