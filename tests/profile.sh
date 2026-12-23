#!/bin/sh
set -eu
umask 077
TURNREEL_APP="$PWD/dist/turnreel"
TURNREEL_SCRATCH=$(mktemp -d)
export TURNREEL_APP TURNREEL_SCRATCH
trap 'rm -rf "$TURNREEL_SCRATCH"' EXIT
blood build direct.main --release -o ./dist/direct
blood build wrapped.main --release -o ./dist/wrapped
./dist/direct > "$TURNREEL_SCRATCH/a"
./dist/wrapped > "$TURNREEL_SCRATCH/b"
cmp "$TURNREEL_SCRATCH/a" "$TURNREEL_SCRATCH/b"
test "$(wc -l < "$TURNREEL_SCRATCH/a")" -eq 3
echo "PASS direct and wrapped four-frame transcripts identical"
blood profile wrapped.main --against ./dist/direct --runs 20 --warmup 2
