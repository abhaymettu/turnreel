# Round 1 checks

Use a private scratch directory and `umask 077`. Select the pinned SDK on PATH.
From the workspace root run `blood pkg fetch` once, then `tests/step0.sh`.
The script copies the pinned packages and the integration probe into a
disposable workspace. Each core package must accept a test using a provided
memory filesystem, then reject the same source changing only that layer to
the OS filesystem. A syntax error or missing dependency fails the control.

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
and every failure. Keep raw samples in private audit evidence.

Use the real store and an already-open database to time at least 100 individual
intent and 100 outcome COMMITs with the monotonic clock, separately by phase.
Check `journal_mode=wal`, `synchronous=2`, `foreign_keys=1` before timing.
Disclose fullfsync and checkpoint settings. Timed commit includes any
checkpoint it triggers. An end-to-end message latency is a different metric.
The two-host paired long-lived proxy test belongs to Round 2.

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
Keep stdout and stderr together. The script prints compiler and host versions,
source revision and dirty paths, release dependencies, hashes and samples.

`fixture.py` checks the native fixture separately, independently reconstructs
the demo's hash chain and grant from a quiescent copy, and verifies rejection
after a grant alteration on that copy. The crash test in `blackbox.py` kills
the live recorder and cleans up its peer process group separately. That test
does not measure orphan cleanup by the recorder itself.
