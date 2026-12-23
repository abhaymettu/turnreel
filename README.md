# Turnreel

Find the first tool call where two runs diverge. Turnreel records a serial MCP stdio session in a local SQLite tape. You can step back to an unanswered call and branch there without starting the server again.

The demo gives a synthetic publisher one approval. It receives the publish and drops the reply. A second connection tries again with a fresh request ID. The approval is already spent. Fork just before the retry and ask for status instead.

## Try it

Use [Blood 0.0.20](https://github.com/anomalyco/blood/releases/tag/v0.0.20) on macOS arm64 with Apple Command Line Tools, or use the [Linux x86_64 setup](tests/README.md#linux). Run from the checkout root. Fetching the locked packages needs network access. The example keeps its tape in a fresh temporary directory.

```sh
umask 077
blood pkg fetch
mkdir -p dist
blood build app.main --release -o ./dist/turnreel
```

```sh
tape=$(mktemp -d)
app="$PWD/dist/turnreel"
HOME="$tape" "$app" demo
HOME="$tape" "$app" diff demo check
```

The demo counts one publish across two connections. The diff prints

```text
> first change 4  request.tool  matched rows 3
  run 1  publish   revision 7    x blocked   already spent
  run 2  status    revision 7    ~ simulated   offline
```

Call 3 stays unknown on both branches. No status request goes over the wire. The demo also runs the finite model checker and prints the shortest counterexample for a broken rule that refunds the approval.

```sh
HOME="$tape" "$app" rewind demo@3
HOME="$tape" "$app" fork demo@3 --next status
HOME="$tape" "$app" show demo check
```

Press **g** to jump to the spent grant, **d** for the first change, **j/k** to move or **[** to step back. **f** previews a fork from A, **Enter** saves it and **q** exits. Use `NO_COLOR=1` for monochrome. Piped output is a plain frame. For an exact frame at the divergence, run `HOME="$tape" "$app" frame 1 2 40 12 d`.

Run `dist/turnreel --help` for the command list. Invoke the demo with an explicit path such as `dist/turnreel demo` so it can launch its own fixture.

Run IDs are local to one tape. `latest` selects the last original recording, `demo` the last guarded fixture and `check` the newest fork. Use numbers to keep a comparison stable. A fork shares its prefix and carries no approval. For recorded servers use `--next stop` to see how much of the run would be omitted.

## Recording overhead

On one Mac arm64 run, the difference between recorded and direct call latency was **0.594 ms at p50, 1.703 ms at p95 and 2.784 ms at p99**. Each path handled 10,000 timed 1 KiB requests over open local sessions. The release binary was 5,841,493 bytes. See [measurements and limits](STATUS.md#full-application-on-mac) and [how to reproduce them](tests/README.md#timing).

## Record a local server

Only `demo` controls a one-shot operation. **An ordinary recorded tool can act twice if retried.** Use a cooperative test server with public tool names and disposable data. The recorder passes live messages through, stores metadata and omits arguments and results. Hidden changes remain unknowable. [Protocol limits and measurements](STATUS.md) describe the supported subset.

```sh
example=$(mktemp -d)
HOME="$example" "$app" record -- "$app" fixture <<'MCP'
{"jsonrpc":"2.0","method":"initialize","id":1,"params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"example","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","method":"tools/list","id":"1"}
{"jsonrpc":"2.0","method":"tools/call","id":3,"params":{"name":"inspect","arguments":{}}}
MCP
HOME="$example" "$app" replay latest
```

The last row is `4  inspect [slot 1]    = ready`. To record another server, use `record -- /absolute/executable arg...`. The child inherits OS permissions and gets an empty environment. Only protocol replies go to stdout. The run number goes to stderr. Keep credentials out of command lines.

Keep `$HOME/.turnreel` private and use `umask 077`. Remove the recorder prefix to stop recording. Keep the tape and sidecars together. Reconcile unknown outcomes before retrying. See [the checks](tests/README.md) to reproduce the proof, process kill, terminal frames and benchmarks.
