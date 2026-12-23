#!/bin/sh
# Use a clean Linux x86_64 checkout with the pinned SDK and Clang/lld.
set -eu
umask 077
uname -smr
test "$(uname -sm)" = "Linux x86_64"
getconf GNU_LIBC_VERSION
clang --version
ld.lld --version
blood --version
blood pkg fetch
./tests/step0.sh
mkdir -p dist
blood build app.main --release -o ./dist/turnreel
wc -c ./dist/turnreel
readelf -d ./dist/turnreel | grep NEEDED
./dist/turnreel verify
for test in fixture blackbox travel frames; do
    python3 -B "tests/$test.py" ./dist/turnreel
done
echo 'PASS Linux x86_64 build and smoke'
