#!/bin/sh
# Complete Darwin check. Run from a clean tracked checkout.
set -eu
umask 077
test -z "$(git status --porcelain)"
git rev-parse HEAD 'HEAD^{tree}'
python3 --version
blood pkg fetch --offline
./tests/step0.sh
./tests/round1.sh
for binary in ./dist/turnreel ./dist/turnreel-z; do
    "$binary" verify
    python3 -B tests/cli.py "$binary"
    python3 -B tests/travel.py "$binary"
    python3 -B tests/frames.py "$binary"
    python3 -B tests/terminal.py "$binary"
done
./tests/smoke.sh
python3 -B tests/examples.py
./tests/profile.sh
uptime
python3 -B tests/warm.py ./dist/turnreel
uptime
test -z "$(git status --porcelain)"
echo 'PASS Round 2 Mac checks'
