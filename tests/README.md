# Reproducing Turnreel

Use a private scratch directory and `umask 077`. Select the pinned SDK on PATH.
From the workspace root run `blood pkg fetch` once, then `tests/step0.sh`.
The script copies the pinned packages and the integration probe into a
disposable workspace. Each core package must accept a test using a provided
memory filesystem, then reject the same source changing only that layer to
the OS filesystem. A syntax error or missing dependency fails the control.

## Quick checks

After building from the [README](../README.md), run these commands from the checkout root.

```sh
./dist/turnreel --help
python3 -B tests/cli.py ./dist/turnreel
python3 -B tests/fixture.py ./dist/turnreel
python3 -B tests/terminal.py ./dist/turnreel
./tests/smoke.sh
```

The CLI test checks help and error exits, a bare executable name, explicit relative demo startup and rejection of a relative server path. The fixture test requires a fresh HOME to stay empty under `umask 022`. The terminal test checks color with empty `NO_COLOR`, monochrome with `NO_COLOR=1` and restoration after exit. The smoke script prints a short WAL sample and the first replay rows.

## Frozen baseline protocol

Measure the CLI build on Darwin arm64 with the same SDK, checkout and link
settings under `--release` and `--release --opt z`. Report each file size
in bytes, plus the sizes of separate stripped copies. Record runtime libraries.
Never install the stripped copies over either measured executable.

For the first-reply baseline, time 100 independent launches per build from
before spawning the recorder to the complete validated initialize reply from
its child. Use a fresh tape, the same absolute fixture path, no warmup and
no background client. Alternate order by pair. This includes process startup,
database setup and the first exchange with a warm OS cache. Do not label it
disk-cold or subtract a guessed cost. Report nearest-rank p50, p95, p99
and every failure. The driver prints every sample in nanoseconds before its summary.

Use the real store and an already-open database to time at least 100 individual
intent and 100 outcome COMMITs with the monotonic clock, separately by phase.
Check `journal_mode=wal`, `synchronous=2`, `foreign_keys=1` before timing.
Disclose fullfsync and checkpoint settings. Timed commit includes any
checkpoint it triggers. An end-to-end message latency is a different metric.
The warm proxy test below measures a different quantity.

## Black-box requirements

- Compare the exact successful stdout transcript with the direct fixture.
  Send initialization, initialized notification, tool discovery, a call,
  a repeat under a new ID and a ping. Distinguish string and integer IDs.
- Vary chunk boundaries, coalesce lines, and include a non-ASCII argument.
  Reject escaped duplicate keys at depth, truncated EOF, invalid UTF-8,
  malformed envelopes, reused IDs and mismatched response types.
- Use independent synthetic markers for argument, response, error, environment
  and stderr. Check the main file and live sidecars before close, then every
  remaining file and the offline rendering. Exclude the client pipe. Exercise
  valid 64-byte, invalid 65-byte and terminal-control discovery names.
- Kill the recorder with SIGKILL after the child observes a request and before
  the reply. Reopen without the child, require an unknown outcome and verify
  the durable prefix with an independent SQLite reader on a scratch copy.
  A process kill does not simulate power loss.
- Require a spent grant and exactly one observed fixture publish for the
  loss-and-retry case. Replaying twice must not contact a child.

After the native application is available, run the independent client with
`python3 -B tests/blackbox.py ./dist/turnreel` and collect startup samples with
`python3 -B tests/baseline.py ./dist/turnreel ./dist/turnreel-z`. Python is
only a test driver. The startup experiment uses the release executable's
`fixture` subcommand as its child in both arms. Test data contains synthetic
markers only. The black-box driver expects HOME to select an isolated root and
`replay latest` to open the newest recording under it.

## Complete Mac run

Use `./tests/round1.sh` after the integration probe. It builds the witness
and both application variants, runs the two independent clients on each,
measures release commits and runs the balanced first-reply experiment.
The script prints compiler and host versions, source revision and dirty paths,
release dependencies, hashes and samples. To save a full Mac run outside the
checkout and check both executable sizes, use a clean Git checkout and run

```sh
umask 077
blood pkg fetch
results=$(mktemp)
./tests/round2.sh >"$results" 2>&1 && tail -1 "$results"
wc -c dist/turnreel dist/turnreel-z
```

The last line of a successful run is `PASS Round 2 Mac checks`. Read the raw
samples and diagnostics with `less "$results"`.

`fixture.py` checks the native fixture separately, independently reconstructs
the demo's hash chain and grant from a quiescent copy, and verifies rejection
after a grant alteration on that copy. The crash test in `blackbox.py` kills
the live recorder and cleans up its peer process group separately. That test
does not measure orphan cleanup by the recorder itself.

## Time travel and viewer

From a clean checkout with the packages fetched, run `./tests/round2.sh` on the Mac. It includes the integration probe, both capability controls, the Round 1 checks, both release builds, and the following independent exercises. Leave Python assertions enabled.

- `python3 -B tests/travel.py ./dist/turnreel` compares the prefix at every demo boundary, changes the first, middle and last calls, exercises nested links and a strict prefix, and checks a stopped database with independent SQLite. It also changes hidden arguments without changing the projection, then changes a visible response class.
- `python3 -B tests/frames.py ./dist/turnreel` compares every captured byte against a fixed monochrome frame at 40×12, 80×24 and 120×40. Blank rows count. `python3 -B tests/terminal.py ./dist/turnreel` uses private pseudo-terminals to resize and exit three ways. Only the confirmed fork may persist.
- `python3 -B tests/examples.py` runs the README's post-build examples with a fresh temporary HOME and checks the printed diff and recorded call. Review the shell blocks before running edited documentation.
- `./dist/turnreel verify` requires exhaustive exploration, all five coverage bits, the refund mutant and a token round trip. The separate `./dist/witness replay bt1_17_turnreel-trace-v1_1_1_0_1_5_8_9_12_1_5_8` returns zero for that exact failure. Changing the final action to 9 must fail.

## Timing

`python3 -B tests/warm.py ./dist/turnreel` uses ten paired sessions, alternating which arm starts first. The client sends initialize, initialized and list before 100 warmups and 1,000 timed inspect calls per session. Each request is 1,024 bytes including LF. IDs are unique and padding is synthetic. Each response must match the expected bytes exactly. One arm talks to the release fixture directly, the other through the same release recorder. Both use a single long-lived connection and one request at a time. The recorder commits intent and outcome with synchronous FULL. Verify counts on a stopped copy after timing.

The monotonic interval spans write, flush and receipt of the full response. Nearest-rank pooled percentiles and their differences describe these samples. The paired statistic is the median of ten within-pair p95 differences. The percentile interval resamples those ten pairs with replacement 10,000 times, seed 20261223. A repeated synthetic inspect call measures one workload. It cannot estimate a particular agent's cost.

`./tests/profile.sh` separately measures whole commands using Blood's built-in comparison. Each driver spawns the same native fixture with or without the recorder, sends four frames and captures three replies. Compare the transcripts byte for byte first. A temporary tape accumulates wrapped runs. This comparison includes launch and shutdown.

## Linux

On Linux x86_64 use the matching SDK, glibc 2.27+, a Haswell or Zen class CPU or later, Clang 16+, lld, libc development headers, Git, Python 3.10+ with SQLite and binutils. Put the LLVM bin directory on PATH and run `./tests/linux.sh`. See [STATUS.md](../STATUS.md) for which checks have actually run.
