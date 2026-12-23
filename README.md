# Turnreel

See which tool call went unanswered and what happened when the client tried again.

This private Mac prototype records one serial MCP stdio connection. A second mode owns a synthetic publish operation. The fixture accepts the first publish and drops the connection before replying. The retry uses a new connection and a different request ID.

```sh
umask 077
./dist/turnreel demo
./dist/turnreel replay latest
```

On a fresh tape the demo prints

```text
fixture  run 1
  1  inspect   preview A    = ready
  2  prepare   revision 7    = ready
  3  publish   revision 7    ? outcome unknown   grant spent
  4  publish   revision 7    x blocked   already spent
  fixture observed 1 publish across 2 connections
```

Replay reads the saved timeline without starting a server. The last line comes only from the live fixture. Its first process exits with code 42 after receiving the exact publish. Its replacement exits cleanly on EOF. The recorder still cannot say whether the original operation succeeded.

## Try the recorder

From the workspace root, use an isolated home and the bundled native child.

```sh
umask 077
example=$(mktemp -d)
app="$PWD/dist/turnreel"
HOME="$example" "$app" record -- "$app" fixture <<'MCP'
{"jsonrpc":"2.0","method":"initialize","id":1,"params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"example","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","method":"tools/list","id":"1"}
{"jsonrpc":"2.0","method":"tools/call","id":3,"params":{"name":"inspect","arguments":{}}}
MCP
HOME="$example" "$app" replay latest
```

The last row is `4  inspect [slot 1]    = ready`. Use `replay 1` for a specific run. The recorder emits its run number on stderr. Only protocol replies go to stdout. Remove the server prefix to stop recording. The example's tape stays in the temporary directory.

For another cooperative synthetic server, supply `record -- /absolute/executable arg...`. The child gets an empty environment and its usual OS permissions. This mode observes calls. It gives no approval protection to arbitrary tools. Use only disposable local data and servers with public tool names. Never pass credentials on the command line.

The tape lives under `$HOME/.turnreel`. Its local directory must be private and the process must use `umask 077`. Keep the database and sidecars together. A failed or incomplete call can leave an unknown outcome. Reconcile it independently before retrying. See [STATUS.md](STATUS.md) for the protocol subset, trust assumptions and measurements.

## Build and check

Use Blood 0.0.20 on macOS arm64 with Apple clang available. Start at the repository root.

```sh
umask 077
blood pkg fetch
./tests/step0.sh
mkdir -p dist
blood build app.main --release -o ./dist/turnreel
blood build witness.main --release -o ./dist/witness
./dist/witness
```

The witness executable checks the same reducer used by the demo. Its test-only variant mistakenly refunds a lost publish. Reproduce that failure with

```sh
./dist/witness replay bt1_17_turnreel-trace-v1_1_1_0_1_5_8_9_12_1_5_8
```

Exit zero means the expected second dispatch was reproduced in the finite model. No tool runs. See [tests/README.md](tests/README.md) for the independent checks.
