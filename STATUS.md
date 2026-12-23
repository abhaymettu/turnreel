# Turnreel · experimental

**December 23, 2026 Central.** Source revision `fe1d28bf331a37d0ccb2e36ef04cd96e574ef88b`, macOS 27.2.1 arm64, Apple clang 21.0.0, `blood 0.0.20 (#9858feae, store vintage #c0ae8ad1)`. Both release builds passed the synthetic relay, owned demo and process-kill checks. Use only for local experiments with cooperative peers and disposable data.

**Most important limit.** An ordinary server can act and lose its reply. The recorder marks the result unknown. An ordinary retry can act twice. Only the bundled demo owns a one-shot dispatch channel. Never use this build to approve or protect real work.

An independent review of `d5235c5` reproduced the proof, crash recovery, offline behavior and terminal checks. It requested changes to licensing, documentation and first-run behavior. The [local checks](tests/README.md#quick-checks) exercise the revised CLI, permissions and terminal behavior.

## What works

- The serial stdio relay forwards validated frames and records metadata before dispatch and before releasing a reply. A fresh session uses one child with an empty environment and discarded stderr. Replay reads saved rows offline. It validates predecessor hashes, order, head, version and grant consistency before printing anything.
- The synthetic demo commits the grant consumption and intent together. It observes one accepted publish, records the lost reply and blocks a retry under a new ID on a fresh connection. A separate SQLite reader reproduced all seven node addresses and the grant's spending ordinal. Resetting the grant on a disposable copy caused replay to refuse it.
- In both builds a SIGKILL after the test peer received a tool request left a live WAL. Independent SQLite integrity and foreign-key checks passed on a stopped copy. The original reopened twice with the same unknown call. The test driver cleaned up the peer separately.
- Positive and negative controls for both zero-capability packages accepted a memory filesystem, rejected the system provider for missing `.Fs`, then accepted the identical source with that test grant. Three native integration and consumer tests passed on the expanded workspace. This checks one provider boundary.
- The independent peer matched direct stdout for success, tool error and RPC error. Tests covered 21 invalid requests, a reply ID type mismatch, exactly 1 MiB, CRLF, fragmented replies and a split UTF-8 request. Synthetic markers for arguments, IDs, environment, errors, results and stderr were absent from checked files and diagnostics. Valid public tool names up to 64 ASCII bytes survived. The 65-byte and terminal-control names became `unknown_tool`.

## Linux x86_64

The previous implementation at `f10f774` passed `tests/linux.sh` on Linux 7.0.0-38-generic, glibc 2.36, Debian Clang and lld 19.1.7, Blood 0.0.20 (#46d1449e, store vintage #c0ae8ad1). The 6,336,624-byte release executable lists libc.so.6 and libm.so.6. The smoke run covered dependency verification, capability controls, model and refund witness, parity, metadata markers, SIGKILL and reopen, history, six tampered copies and all three monochrome frames. The standalone proof command also built and replayed the eight-step token. The independent fixture hash chain and witness matched the Mac. Interactive PTY behavior, size optimization and timing on Linux remain unmeasured. For the required toolchain and command see [Linux checks](tests/README.md#linux).

## Offline behavior

A demo or recording has an immutable ordered list of projected calls once its writer exits. Rewind reads through a chosen boundary. A fork creates one run plus one parent link in a single transaction. The link stores the position, preceding node and an optional synthetic status action. It owns no events or grants. A branch is read by validating the source and reconstructing its prefix. At most 32 parent links are allowed. No checkout, filesystem restoration or reissue of the original calls occurs.

The first difference compares call ordinal, method, public label, slot, repeat count, denial and outcome. A strict prefix reports the first missing row. A recorded intent with no final row renders as unknown. Independent metadata recordings report where the hidden payloads first become incomparable, even if the projections match. Neither tool arguments nor arbitrary responses can be reconstructed. A content hash is a local consistency check. A writer able to rewrite the database could recompute it.

The monochrome viewer and non-TTY fallback share one renderer. The tests compare the complete frame at three sizes. In a private pseudo-terminal the test resizes twice and restores cooked line input on quit, Ctrl-C and confirmation. It verifies every termios field after that input. Only the confirmed preview creates a new branch.

## Known broken and fault ledger

All entries apply to the Mac toolchain above. To reproduce the checks, run `./tests/round2.sh` in a clean checkout after `blood pkg fetch`. See [the full procedure](tests/README.md#complete-mac-run).

1. **Open · size budget missed.** Build with each flag set below and run `wc -c`. The original goal was under 1,000,000 bytes. Even the earlier CLI exceeded 4 MB. The size target is retired. Keep the database, validation and sync settings intact. See [build sizes](#launch-and-first-reply).
2. **Fixed · permissive file creation.** In a fresh temporary HOME with `umask 022`, run `demo`. Expected refusal before a tape or child exists. A development build wrote mode 0644 files inside the 0700 directory and refused them on replay. The fix probes creation mode with an empty exclusive sibling before opening the tape and rechecks files before recording. The current build also probes before creating a new directory. With `umask 022` a fresh HOME stays empty and an existing directory survives. `tests/fixture.py` also checks a shared directory and a symlinked sidecar.
3. **Fixed · PRAGMA readback.** Calling `db.query("PRAGMA journal_mode")` in the development baseline returned `Error.Sql { at: 0 }` instead of a row. Measurement stopped. Use prepared statements, copy the column while live and finish against the owning database. Fixed in `4037613`, retested Dec 23 with the 200-commit run. Run `./tests/smoke.sh` to inspect the live settings. No upstream compiler defect established.
4. **Fixed · Ctrl-C during preview.** In a PTY run `show 1 2` on a fresh demo, press g and f, then Ctrl-C. The first viewer intercepted the modified key, redrew and stayed open past the eight-second test timeout. Return unhandled modifiers to the default runtime handler. Fixed in `c512a94`, retested Dec 23 by `tests/terminal.py`. Darwin sets PENDIN when canonical mode resumes, so the test sends a line and checks that the pending bit clears too.
5. **Fixed · standalone proof build.** At `bb297d2`, `blood check` passed but `blood build witness.main --release` refused line 99 with `unsupported generics`. A fresh copy and a different workspace order both reproduced it. `f10f774` gives the standalone command its own entry package. Both the app and `proofcli.main` call the same witness, now granted only Stdio. The standalone binary accepts the eight-step token and rejects the altered token. The compiler's underlying cause is unknown.

## Full application on Mac

One clean source archive built with the relay, SQLite, viewer and proof. The Mac was under shared system load. Executable sizes describe this build and can vary between builds. See [the timing protocol](tests/README.md#timing) for the commands and corpus. Each percentile uses nearest rank.

### Warm tool calls

Ten paired sessions with alternating order. Each connection completed setup and 100 warmups before 1,000 timed calls. Each 1,024-byte inspect request produced the expected reply. The recorder committed intent and outcome at FULL sync. Each arm contributed 10,000 observations. The last row subtracts the direct percentile from the recorded percentile.

| Path | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|
| Direct | 0.010625 | 0.018000 | 0.026583 |
| Recorded | 0.604417 | 1.721333 | 2.810125 |
| Difference | 0.593792 | 1.703333 | 2.783542 |

The median within-pair p95 difference was 1.738 ms. Resampling the ten pairs gave a 95% percentile interval of 1.565 to 1.873 ms. This describes repeated local inspect calls on one machine. The separate Blood profile compares whole four-frame commands including startup and shutdown. Its verified transcript establishes parity. Host load made the development timing comparison inconclusive.

### Launch and first reply

Each row includes 100 successful launches in a fresh HOME, with a new tape, the same release fixture and a validated initialize reply. Order alternated. OS caches may be warm. Both executables list only libSystem.B.dylib. Stripped copies are for size comparison only.

| Build | File bytes | Separate strip -x bytes | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|---:|
| --release | 5,841,493 | 5,841,525 | 36.909 | 44.001 | 46.018 |
| --release --opt z | 4,604,231 | 4,604,263 | 37.499 | 43.304 | 45.696 |

### WAL commit

The release build timed 100 COMMITs per phase on an open database. Settings read back as WAL, synchronous FULL, foreign keys on, fullfsync off and autocheckpoint 1000. A triggered checkpoint counts toward its commit. These timings cannot establish power-loss durability.

| Phase | p50 ns | p95 ns | p99 ns |
|---|---:|---:|---:|
| Intent | 177,250 | 465,875 | 540,833 |
| Outcome | 179,334 | 462,250 | 512,667 |

## Earlier CLI measurements

The earlier app at `4037613` did not embed the viewer or proof. Keep these measurements separate from the full application.

One Mac run under shared system load. Wall-clock process launch through a complete validated initialize reply, fresh temporary HOME and tape per launch, same release fixture, alternating order, no warmup. OS caches may be warm. Each row has 100 successful launches. Percentiles use nearest rank.

| CLI build | File bytes | Separate strip -x bytes | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|---:|
| --release | 5,210,949 | 5,210,981 | 36.595 | 41.514 | 43.480 |
| --release --opt z | 4,072,871 | 4,072,903 | 36.692 | 43.616 | 45.923 |

Both original binaries list only libSystem.B.dylib. The stripped copies grew 32 bytes and the tool warned about invalidating the code signature. They were measured for size only. Production paths use the original binaries. No interpreter or system SQLite dependency.

Release, open database, 100 samples per phase, monotonic COMMIT call duration, including any triggered checkpoint. Readback was WAL, synchronous FULL (2), foreign keys on, fullfsync off, autocheckpoint 1000. This measures the default ordered drain. It cannot establish power-loss durability.

| Phase | p50 ns | p95 ns | p99 ns |
|---|---:|---:|---:|
| Intent | 228,750 | 501,291 | 561,000 |
| Outcome | 221,584 | 481,084 | 553,750 |

## Proved in this finite model

The release witness calls production `kernel.step`. Exact breadth-first exploration produced `Proof.Proved`, exhausted true, 142 states, 560 edges and maximum depth 14. A separate truth table tested all 64 combinations of six binding predicates. The model has one logical grant, two serialized claimant identities, one offline branch flag, 15 action codes, atomic old/new commit outcomes, crashes, reopen and an independent send counter. The five coverage checks include settlement, denial after recovery, both ambiguous outcomes and a dispatch by the second claimant.

The observer checked at most one dispatch, a spent grant with matching intent before dispatch, no fork dispatch, no invalid reservation and no settlement without intent. The database, compiler, child, actual paths, network, OS and secrecy of arbitrary strings lie outside this proof. No simultaneous database writers were modeled.

The only planted fault refunds an unsettled grant on reopen. Its shortest one-shot failure took eight actions, `1 5 8 9 12 1 5 8`. The project codec wraps that numeric trace in a `turnreel-trace-v1` tape. Standalone replay reproduced the failure and rejected a changed final action. See [the test instructions](tests/README.md) for the exact token.

## Unsupported

- Serial MCP 2025-11-25 only. Initialize, initialized notification, ping, tool listing without pagination and calls to discovered tools with text content. Bounded subset validation. No duplex requests, streaming, tasks, cancellation or agent-specific integration. One outstanding request, 10 s response deadline, requested child timeout 300 s. No hard end-to-end deadline for a blocked write or idle client.
- Only public discovery names matching `[A-Za-z0-9._:/-]{1,64}` may be stored verbatim. Such a name can itself disclose a secret. Trust the operator, selected executable, HOME, local account and file ownership. File modes and final-component symlinks are checked. Hard links, ancestor substitution, ACLs and same-user races remain outside the boundary. No database import, encryption or tamper authentication.
- A repeat means identical consecutive serialized tool params. Three trigger a warning. Call timing, price, request bodies, response contents and exact tool behavior cannot be recovered. A ready notification row means the write completed. No peer acknowledgement exists for notifications.
- No real approval, filesystem confinement, live tool retry, persisted permission recovery, shell interception or workspace restoration. One local writer and quiescent replay only. Start a new run after interruption. An unverifiable run fails closed on replay.

## Unverified

Real agent integration, third-party server compatibility, additional authority controls, the full crash matrix, power loss, stalled writes, concurrent access, fuzz campaigns and other mutants remain open. The single-writer implementation validates the full ancestry before branching. It has no constant-time navigation guarantee. Long tapes, terminal accessibility outside the tested sizes, fullfsync, larger warm workloads and cross-machine performance remain unmeasured.
