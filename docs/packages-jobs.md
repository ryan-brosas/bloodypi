# Background jobs (`pi_jobs`, `jobs` tool, `bloodypi jobs`)

`packages/jobs` (`pi_jobs`) provides a native Blood 0.0.30 job runner, 1 MiB stream spooler, state machine, watchdog, detached supervision, and NDJSON `serve` protocol. It compiles directly into `./bloodypi` with no external runtime.

## Architecture (`packages/jobs`)

- **Detached supervision (`runner`, `session`):** `start_detached` initializes `<state_dir>/jobs/<id>/` (`meta.json`, `stdout.ring`, `stderr.ring`, `events.jsonl`) and launches `nohup <self_exe> jobs __supervise <store_dir> <id> <timeout_ms> <command> &` so jobs survive caller exit. `supervise_job` spawns the child via `std.sys.Process`, streams stdout/stderr into the 1 MiB ring spools, enforces timeouts/stop markers, and writes `receipt.json` / `result.json`. `wait_detached`, `stop_detached`, and `status_job` also recover orphaned dead PIDs.
- **Stream spooling (`streams`, `spool`):** Decodes incremental UTF-8 output and stores stdout and stderr in 1 MiB ring buffers (`stdout.ring`, `stderr.ring`) with 16-byte headers (`count`, `closed`), offset tailing, `omittedBytes` accounting, and `eof` signaling.
- **Job store (`store`):** Persists job directories under `<state_dir>/jobs/` (default `<cwd>/.bloodypi/runtime/jobs/`) with a `.jobs-store.json` version marker and strict job ID validation (rejecting `/`, `\`, `..`, and leading `.`).
- **State machine (`jobs`):** Tracks `Starting`, `Running`, `Exited`, `Failed`, `Stopped`, and `TimedOut` transitions and bounded event rings.
- **Watchdog and monitor (`watchdog`, `monitor`):** Polls process liveness, enforces timeout deadlines, and escalates `SIGTERM` to `SIGKILL`.
- **Decisions and wire codecs (`decision`, `wire`, `codec`):** Validates approval requests, verdicts, and `ConcurrentBudget` accounting.
- **Reports, batch supervision, and NDJSON `serve` (`report`, `serve`):** Formats JSON and human-readable job reports (`receipt.json`, `result.json`), runs budgeted batches (`run_batch`), and dispatches interactive NDJSON requests (`handle_serve_line`).

## Built-in `jobs` tool

The `jobs` tool is registered in `pi_coding_agent.core.tools.registry` and can be called directly by the model or from Lua inside `bloodmode` via `call_tool("jobs", ...)`.

Supported `action` values:

- `start`: Spawn a detached background command (`command` required; optional `id`, `timeout_ms`, `wait`, `state_dir`). Returns `{ id, state, pid }` immediately unless `wait: true` is set.
- `wait`: Block until job `id` exits or `timeout_ms` elapses.
- `tail`: Read bounded output (`id` required; optional `stream` `"stdout"` or `"stderr"`, `offset`, `max_bytes`).
- `status`: Return the current state and metadata for job `id`.
- `list`: List tracked jobs in `state_dir`.
- `stop`: Terminate a running job `id` with `SIGTERM` followed by `SIGKILL`.
- `close`: Stop (if still running) and reap/release job `id`.
- `serve`: Execute a batch of `commands` under a bounded job budget.

## CLI (`bloodypi jobs`)

Manage background jobs from the terminal with `bloodypi jobs <subcommand>`:

- `bloodypi jobs start [--id <id>] [--timeout-ms <ms>] [--wait] [--state-dir <dir>] [--] <command>`
- `bloodypi jobs list [--state-dir <dir>]`
- `bloodypi jobs status <id> [--state-dir <dir>]`
- `bloodypi jobs tail <id> [--stream stdout|stderr] [--offset <n>] [--max-bytes <n>] [--state-dir <dir>]`
- `bloodypi jobs wait <id> [--timeout-ms <ms>] [--state-dir <dir>]`
- `bloodypi jobs stop <id> [--grace-ms <ms>] [--state-dir <dir>]`
- `bloodypi jobs close <id> [--state-dir <dir>]`
- `bloodypi jobs serve [--state-dir <dir>] [--max-concurrent <n>]` (interactive NDJSON stdin/stdout loop)
- `bloodypi jobs __supervise <store_dir> <id> <timeout_ms> <command> [cwd]` (internal detached supervisor entry point)

## `serve` NDJSON Protocol

`bloodypi jobs serve` reads one JSON object per line from `stdin` and writes one correlated JSON reply per line to `stdout`:

- `{"id": 1, "op": "ping"}` -> `{"id": 1, "ok": true, "op": "ping", "pong": true}`
- `{"id": 2, "op": "start", "jobId": "...", "command": "...", "timeoutMs": 30000}` -> `{"id": 2, "ok": true, "op": "start", "jobId": "...", "pid": 1234, "state": "running"}`
- `{"id": 3, "op": "status", "jobId": "..."}` -> `{"id": 3, "ok": true, "op": "status", "result": {...}}`
- `{"id": 4, "op": "tail", "jobId": "...", "stream": "stdout", "offset": 0, "maxBytes": 65536}` -> `{"id": 4, "ok": true, "op": "tail", "result": {"offset": 0, "text": "...", "next": ..., "eof": ...}}`
- `{"id": 5, "op": "wait", "jobId": "...", "timeoutMs": 5000}` -> `{"id": 5, "ok": true, "op": "wait", "result": {...}}`
- `{"id": 6, "op": "stop", "jobId": "...", "graceMs": 2000}` -> `{"id": 6, "ok": true, "op": "stop", "result": {...}}`
- `{"id": 7, "op": "list"}` -> `{"id": 7, "ok": true, "op": "list", "result": {"jobs": [...], "truncated": false}}`
- `{"id": 8, "op": "close", "jobId": "..."}` -> `{"id": 8, "ok": true, "op": "close", "jobId": "...", "closed": true}`
- `{"id": 9, "op": "decision", "verdict": "approve|deny|escalate", ...}` -> `{"id": 9, "ok": true, "op": "decision", "decision": {...}, "remainingTokens": ..., "stopped": false}`
- `{"id": 10, "op": "quit"}` -> `{"id": 10, "ok": true, "op": "quit", "quitting": true}` (exits cleanly)

## Conformance E2E Verification

Run the standalone conformance suite against a compiled `./bloodypi` binary:

```bash
python3 ./.agents/skills/verify-bloodypi/scripts/verify-jobs-conformance.py --bin ./bloodypi
```

It verifies detached async start (`< 1.0s`), live incremental `--offset` tailing + `stop` + `wait` + `eof: true`, 1 MiB ring-buffer wraparound (`> 1.5 MiB`), timeout kill (`< 2.5s`), concurrent `list`/`close`/path-traversal rejection, and interactive `serve` NDJSON round-trips.
