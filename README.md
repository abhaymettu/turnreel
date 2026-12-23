<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/wordmark-dark.svg">
    <img src="docs/wordmark-light.svg" alt="Turnreel" height="64">
  </picture>
</p>

**Rewind an agent's tool calls, try another path and see what changes first.**

Turnreel is a flight recorder for MCP tools. When a reply goes missing, you can go back to that call and fork the timeline offline, without touching the server again.

[Quickstart](#quickstart) · [Verification](#verification) · [License](#license)

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/hero-small-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/hero-small-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.svg">
    <img src="docs/hero-light.svg" alt="The turnreel demo timeline. Calls 1 to 3 are shared and end in a publish with an unknown outcome. At call 4, run 1 tries to publish again and is blocked, while run 2 simulates a status check offline.">
  </picture>
</p>

In the demo, a publish goes through and its reply never arrives. Run 1 tries again and is blocked, because its one approval is spent. Run 2 forks from the lost reply and simulates a status check instead.

## How it works

**It writes before it sends.** Each call is committed to a local SQLite tape before the server sees it, and each outcome before you get the reply. Kill the recorder mid-call and the tape reopens with that call marked unknown.

**Forks stay offline.** A fork shares history up to the call you pick and inherits no approval. `diff` skips everything that matched and lands on the first recorded change.

**The one-shot rule is checked in every state.** `verify` walks all 142 states of the demo's approval model, crashes included, and finds no way to publish twice on one approval.

**Recording adds 0.59 ms to a median call.** That is 10,000 local calls with the recorder against 10,000 without, [on one arm64 Mac](#verification).

## Quickstart

You need [Blood 0.0.20](https://github.com/anomalyco/blood/releases/tag/v0.0.20) and Apple Command Line Tools on an arm64 Mac. There is a separate [Linux setup](tests/README.md#linux).

Clone and build:

```sh
git clone https://github.com/abhaymettu/turnreel
cd turnreel
umask 077
blood pkg fetch
mkdir -p dist
blood build app.main --release -o ./dist/turnreel
```

Record the demo, then ask where its two runs part ways:

```sh
./dist/turnreel demo
./dist/turnreel diff demo check
```

```text
> first change 4  request.tool  matched rows 3
  run 1  publish   revision 7    x blocked   already spent
  run 2  status    revision 7    ~ simulated   offline
```

### Step through a fork

Rewind to the lost reply, fork from it and open the two runs together:

```sh
./dist/turnreel rewind demo@3
./dist/turnreel fork demo@3 --next status
./dist/turnreel show demo check
```

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/viewer-dark.svg">
    <img src="docs/viewer-light.svg" width="480" alt="The terminal viewer with call 3 selected. The publish has an unknown outcome and the grant is spent. A prompt offers to save a fork that checks status next.">
  </picture>
</p>

`j` / `k` to move, `g` for the spent approval, `d` for the first difference, `f` to preview a fork and `Enter` to save it, `q` to quit.

<details>
<summary>Run names, storage and monochrome output</summary>

- `demo` is the last demo, `check` the newest fork and `latest` the last original recording. Every run also has a number, which stays the same as you add more.
- Runs are kept in `~/.turnreel`, readable only by you. Turnreel stops if `umask 077` is missing. Set `HOME` to a scratch folder to keep an experiment separate.
- Set `NO_COLOR=1` for monochrome. Piping `show` prints a single frame.

</details>

## Record your own server

Put `record --` and an absolute path in front of a stdio MCP server:

```console
./dist/turnreel record -- /absolute/path/to/server
```

Turnreel is experimental, so start with a test server and disposable data. Recording observes a server and leaves its behavior alone. The rule that blocked the second publish belongs to the demo.

<details>
<summary>Try it with the bundled server</summary>

This sends four MCP messages to the bundled server, then reads the tape offline.

```sh
./dist/turnreel record -- "$PWD/dist/turnreel" fixture <<'MCP'
{"jsonrpc":"2.0","method":"initialize","id":1,"params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"example","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","method":"tools/list","id":"1"}
{"jsonrpc":"2.0","method":"tools/call","id":3,"params":{"name":"inspect","arguments":{}}}
MCP
./dist/turnreel replay latest
```

The last row is `4  inspect [slot 1]    = ready`. Protocol replies go to stdout and the run number goes to stderr.

</details>

<details>
<summary>What gets recorded, and what the server can access</summary>

- The tape holds call metadata, including public tool names. It leaves out arguments and results, so two calls with different payloads can look identical.
- The server runs with your OS permissions and an empty environment.
- Stop the recording before you replay it. A fork of your own recording ends at the call you choose. Replay never restores files or calls the server.
- Sessions are serial, with one request at a time. See [supported messages and limits](STATUS.md#unsupported).

</details>

## Verification

Run `./dist/turnreel verify` to repeat the proof. It explores the same transition function the demo uses.

| Check | Result |
| --- | --- |
| One approval, every reachable state | 142 states and 560 transitions, no second dispatch |
| Same model with a planted bug that refunds the approval after a crash | Caught, with a shortest failure of 8 steps |
| Parser and decision logic, declared `caps: []` | Compiler rejects the system filesystem |
| Recorder killed mid-call | Tape reopens with the call still unknown |

The proof covers this finite model. The database, operating system and network sit outside it. Read the [proof boundary](STATUS.md#proved-in-this-finite-model) or [replay the 8-step failure](tests/README.md#time-travel-and-viewer).

<details>
<summary>Recording overhead in full</summary>

Round trips for a 1 KiB request to a local test server over open sessions, 10,000 per path, on one arm64 Mac.

| ms | Direct | Recorded | Added |
| --- | ---: | ---: | ---: |
| p50 | 0.011 | 0.604 | **0.594** |
| p95 | 0.018 | 1.721 | **1.703** |
| p99 | 0.027 | 2.810 | **2.784** |

Added is the recorded percentile minus the direct one. See the [measurements](STATUS.md#full-application-on-mac) or [reproduce the run](tests/README.md#timing).

</details>

[STATUS.md](STATUS.md) lists what works, what is broken and what is still untested.

## License

[MIT](LICENSE)
