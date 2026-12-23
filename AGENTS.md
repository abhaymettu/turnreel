# Working on Turnreel

Start at [README.md](README.md) for the SDK, an isolated demo and exact diff output. Run commands from the checkout root with Blood 0.0.20 on PATH. Apple Command Line Tools and Python 3.10+ with SQLite are needed for the complete Mac checks. Use a clean local Git checkout. Only the initial package fetch needs the network.

```sh
umask 077
blood pkg fetch
./tests/round2.sh
```

Expect two intentional SystemFs rejections followed by successful explicit grants, one accepted fixture publish, a blocked retry, first change at row 4, an exhausted proof and a violated refund mutant. The last line must say `PASS Round 2 Mac checks`. See [test details](tests/README.md) and [known limitations](STATUS.md). Never accept a crash or an unrelated compiler diagnostic as a passing negative control.

## Map

- `workspace.blood` pins the compiler. Keep the reviewed dependency hashes in `package.lock`. Generated `.blood/` and `dist/` stay local. Regenerate with the commands above.
- `app/main.blood` dispatches commands. `app/history.blood` parses run selectors. `app/show.blood` handles confirmation only after the terminal is restored.
- `wire/` validates the bounded line protocol. `kernel/` owns the finite transition function. Preserve `caps: []` and empty test grants for both. `boundary/` and `probe/` check the consumer and integration edges.
- `relay/` launches the chosen executable and owns the synthetic fixture. Never launch a real tool during replay, diff, fork, frame or verification. A child runs with the caller's OS authority. Use only disposable local fixtures in tests.
- `store/` owns tape creation, commits, hash checks and parent links. Commit intent and grant consumption before dispatch. Commit outcomes before releasing replies. An unanswered write stays unknown. Never restore authority on a branch. Keep protocol payloads, IDs, paths and diagnostics out of the tape. Only public discovery labels may survive.
- `viewer/` consumes projected rows. Preserve text markers, monochrome frames and keyboard navigation. `witness/` checks the production reducer. `proofcli/` provides the standalone replay command. Keep planted faults out of the live path. `timing/` holds the separate profiling drivers.

## Recovery

Set HOME to a fresh private directory for each experiment. Use `umask 077` before recording or forking. On interruption, stop writers and keep the database and every sidecar together. Reopen with `replay` using the numeric ID. If validation fails, preserve the whole directory and start over in a different HOME. Reconcile unknown operations independently. Never delete sidecars to force a pass. Only inspect stopped disposable copies with other SQLite tools.

These checks require no account or credentials. Publishing, signing and connecting to real services are separate owner decisions.
