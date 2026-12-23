#!/bin/sh
set -eu
umask 077
HOME=$(mktemp -d)
export HOME
trap 'rm -rf "$HOME"' EXIT
./dist/turnreel bench-wal > "$HOME/bench"
head -4 "$HOME/bench"
./dist/turnreel replay latest > "$HOME/read"
head -4 "$HOME/read"
