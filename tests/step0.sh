#!/bin/sh
# Run in a scratch copy to leave clean sources even after a failed check.
set -eu
umask 077
cd "$(dirname "$0")/.."
work=$(mktemp -d "${TMPDIR:-/tmp}/turnreel-step0.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
cp -R wire kernel boundary probe witness proofcli store relay viewer timing direct wrapped app workspace.blood package.lock "$work/"
mkdir -p "$work/.blood"
cp -R .blood/pkgs "$work/.blood/"
cd "$work"
blood --version
blood pkg fetch --offline
blood check
BLOOD_NO_VERDICT_CACHE=1 blood test --engine native probe boundary
for package in wire kernel; do
    grep -Fx '    caps: []' "$package/package.blood"
    path="$package/authority_tests.blood"
    cat > "$path" <<CONTROL
namespace $package

test "no ambient filesystem" {
    provide { std.sys.MemFs } {
        let _ = std.sys.Fs.exists("fictional")?
    }
}
CONTROL
    blood check "$path"
    sed 's/std.sys.MemFs/std.sys.SystemFs/' "$path" > "$path.tmp"
    mv "$path.tmp" "$path"
    if blood check "$path" >negative.log 2>&1; then
        echo "FAIL $package wired a real filesystem" >&2
        exit 1
    fi
    cat negative.log
    grep -F 'rejected service_wiring' negative.log >/dev/null
    grep -F 'does not declare capability `.Fs`' negative.log >/dev/null
    # Prove this exact program type-checks after granting just the test Fs.
    cp "$package/package.blood" original.manifest
    sed 's/test_caps: \[\]/test_caps: [.Fs]/' original.manifest > "$package/package.blood"
    blood check "$path"
    mv original.manifest "$package/package.blood"
    echo "PASS $package denied SystemFs and accepted the explicit test grant"
    rm "$path"
done
