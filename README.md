# Turnreel

A flight recorder for MCP tools, written in [Blood](https://github.com/anomalyco/blood). Record a serial stdio session, rewind to a tool call and fork the timeline offline. `diff` jumps to the first recorded change without calling the server again.

In the demo, a publisher accepts a call and drops the reply. Did it publish? The recorder can’t tell from the missing reply. The approval is spent, so run A blocks the retry. Run B branches at the lost reply and simulates a status check.

![The demo forks after call 3, an unanswered publish. At call 4, A blocks a second publish and B simulates a status check.](docs/turnreel.svg)

**Only the demo enforces one-shot approval.** An ordinary server can act twice on retry. Turnreel records metadata, including public tool names, and omits arguments and results. Two calls with different payloads can look identical.

## Try it

Use [Blood 0.0.20](https://github.com/anomalyco/blood/releases/tag/v0.0.20) with Apple Command Line Tools on macOS arm64. For Linux x86_64 see [setup](tests/README.md#linux) and [tested versions](STATUS.md#linux-x86_64). From the checkout root, fetch the locked packages and build the native CLI.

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

`demo` creates both runs. The fixture sees **one publish across two connections**. The first three calls match.

```text
> first change 4  request.tool  matched rows 3
  run 1  publish   revision 7    x blocked   already spent
  run 2  status    revision 7    ~ simulated   offline
```

### Step through the fork

In the same shell, rewind to the unanswered call, create another branch and open the viewer. The original run stays intact.

```sh
HOME="$tape" "$app" rewind demo@3
HOME="$tape" "$app" fork demo@3 --next status
HOME="$tape" "$app" show demo check
```

Press **g** to find the spent approval, **d** for the first difference, **j/k** to move and **q** to quit. **f** previews a fork and **Enter** saves it. Set `NO_COLOR=1` for monochrome. Piping `show` prints a single frame.

`demo` selects the last demo, `check` the newest fork and `latest` the last original recording. Use numeric IDs for a stable comparison. A fork shares its parent’s history through the chosen row and inherits no approval.

## Record a local server

Use a cooperative test server with public tool names and disposable data. This example sends four MCP messages to the bundled server, then reads the tape offline.

```sh
umask 077
app="$PWD/dist/turnreel"
example=$(mktemp -d)
HOME="$example" "$app" record -- "$app" fixture <<'MCP'
{"jsonrpc":"2.0","method":"initialize","id":1,"params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"example","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","method":"tools/list","id":"1"}
{"jsonrpc":"2.0","method":"tools/call","id":3,"params":{"name":"inspect","arguments":{}}}
MCP
HOME="$example" "$app" replay latest
```

The last row is `4  inspect [slot 1]    = ready`. Substitute `record -- /absolute/executable arg...` to wrap your own server. The child gets your OS permissions and an empty environment. Protocol replies go to stdout and the run number goes to stderr.

Keep `$HOME/.turnreel` private with `umask 077`. Stop the writer before replay. A fork of an ordinary recording ends at the chosen row. Replay never restores the workspace or calls the server. See [supported messages and limits](STATUS.md#unsupported).

## What the recorder checks

- **Before dispatch**, the [relay](relay/main.blood) commits the intent to a [SQLite tape](store/main.blood) in WAL mode. It commits the outcome before releasing the reply. An unanswered call stays unknown.
- **On replay**, Turnreel checks the hash chain and reconstructs branches from parent links. The [parser](wire/package.blood) and [decision logic](kernel/package.blood) declare `caps: []` in Blood.
- **With `dist/turnreel verify`**, the [model checker](witness/main.blood) explores the same transition function the demo uses. It exhausts 142 states and 560 transitions for one approval. It also checks a deliberately broken rule that refunds the approval after a crash. Eight steps suffice to dispatch twice. [Replay the counterexample](tests/README.md#time-travel-and-viewer) or read the [proof boundary](STATUS.md#proved-in-this-finite-model).

## Recording overhead

On one arm64 Mac, recording added **0.594 ms at p50, 1.703 ms at p95 and 2.784 ms at p99** to a local fixture call. These are differences between percentiles of 10,000 direct and 10,000 recorded 1 KiB requests on open sessions. The release binary was 5,841,493 bytes.

[Measurements](STATUS.md#full-application-on-mac) · [Reproduce the run](tests/README.md#timing) · [MIT license](LICENSE)
