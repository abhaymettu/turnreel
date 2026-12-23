# Turnreel · private Round 1

**December 23, 2026 Central.** Tested implementation `403761392bd75eab54e02f226887e333db65bd97`, macOS 27.2.1 arm64, Apple clang 21.0.0, `blood 0.0.20 (#9858feae, store vintage #c0ae8ad1)`. Both release builds passed the synthetic relay, owned demo and process-kill checks. Use only for local experiments with cooperative peers and disposable data. No independent review yet.

**Most important limit.** An ordinary server can act and lose its reply. The recorder marks the result unknown. An ordinary retry can act twice. Only the bundled demo owns a one-shot dispatch channel. Never use this build to approve or protect real work.

## What works

- The serial stdio relay forwards validated frames and records metadata before dispatch and before releasing a reply. A fresh session uses one child with an empty environment and discarded stderr. Replay reads saved rows offline. It validates predecessor hashes, order, head, version and grant consistency before printing anything.
- The synthetic demo commits the grant consumption and intent together. It observes one accepted publish, records the lost reply and blocks a retry under a new ID on a fresh connection. A separate SQLite reader reproduced all seven node addresses and the grant's spending ordinal. Resetting the grant on a disposable copy caused replay to refuse it.
- In both builds a SIGKILL after the test peer received a tool request left a live WAL. Independent SQLite integrity and foreign-key checks passed on a stopped copy. The original reopened twice with the same unknown call. The test driver cleaned up the peer separately.
- Positive and negative controls for both zero-capability packages accepted a memory filesystem, rejected the system provider for missing `.Fs`, then accepted the identical source with that test grant. Three native integration and consumer tests passed on the expanded workspace. This checks one provider boundary.
- The independent peer matched direct stdout for success, tool error and RPC error. Tests covered 21 invalid requests, a reply ID type mismatch, exactly 1 MiB, CRLF, fragmented replies and a split UTF-8 request. Synthetic markers for arguments, IDs, environment, errors, results and stderr were absent from checked files and diagnostics. Valid public tool names up to 64 ASCII bytes survived. The 65-byte and terminal-control names became `unknown_tool`.

## Known broken and fault ledger

All entries apply to the Mac toolchain above. Round 1 implementation owner is the Turnreel engineering lane. Local evidence is in the private `round1-check.log` by section. Independent retest is pending for every entry.

1. **Open · size budget missed.** Build with each flag set below and run `wc -c`. The goal is under 1,000,000 bytes including a future viewer. Even the smaller CLI exceeds 4 MB. Treat size as a failed target. Keep the database, validation and sync settings intact. Evidence in release sizes and dependencies.
2. **Fixed · permissive file creation.** In a fresh temporary HOME with `umask 022`, run `demo`. Expected refusal before a tape or child exists. A development build wrote mode 0644 files inside the 0700 directory and refused them on replay. The fix probes creation mode with an empty exclusive sibling before opening the tape and rechecks files before recording. Both releases refused the mask with no tape, refused a shared directory and refused a symlinked sidecar. Fixed in `4037613`, retested Dec 23. Evidence in the fixture privacy checks.
3. **Fixed · PRAGMA readback.** Calling `db.query("PRAGMA journal_mode")` in the development baseline returned `Error.Sql { at: 0 }` instead of a row. Measurement stopped. Use prepared statements, copy the column while live and finish against the owning database. Fixed in `4037613`, retested Dec 23 with the 200-commit run. Evidence in development diagnostics and release WAL readback. No upstream compiler defect established.

## Measured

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

The only planted fault refunds an unsettled grant on reopen. Its shortest one-shot failure took eight actions, `1 5 8 9 12 1 5 8`. The project codec wraps that numeric trace in a `turnreel-trace-v1` tape. Standalone replay reproduced the failure and rejected a changed final action. See the README for the exact token.

## Unsupported

- Serial MCP 2025-11-25 only. Initialize, initialized notification, ping, tool listing without pagination and calls to discovered tools with text content. Bounded subset validation. No duplex requests, streaming, tasks, cancellation or agent-specific integration. One outstanding request, 10 s response deadline, requested child timeout 300 s. No hard end-to-end deadline for a blocked write or idle client.
- Only public discovery names matching `[A-Za-z0-9._:/-]{1,64}` may be stored verbatim. Such a name can itself disclose a secret. Trust the operator, selected executable, HOME, local account and file ownership. File modes and final-component symlinks are checked. Hard links, ancestor substitution, ACLs and same-user races remain outside the boundary. No database import, encryption or tamper authentication.
- A repeat means identical consecutive serialized tool params. Three trigger a warning. Call timing, price, request bodies, response contents and exact tool behavior cannot be recovered. A ready notification row means the write completed. No peer acknowledgement exists for notifications.
- No real approval, filesystem confinement, live tool retry, persisted permission recovery, shell interception or workspace restoration. One local writer and quiescent replay only. Start a new run after interruption. An unverifiable run fails closed on replay.

## Unverified

Linux x86_64, real client or server compatibility, independent blind review, additional authority controls, full crash matrix, power loss, stalled writes, concurrent access, fuzz campaigns and other mutants remain open. Rewind, fork, diff, the TUI and the paired warm-proxy benchmark are Round 2 work. The under-2-ms added p95 goal has no result. Neither startup nor isolated COMMIT duration estimates that quantity.
