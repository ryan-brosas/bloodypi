# Background jobs (`pi_jobs`, `jobs` tool, `bloodypi jobs`)

`packages/jobs` (`pi_jobs`) provides a native Blood 0.0.26 job runner, 1 MiB stream spooler, state machine, watchdog, and batch supervisor. It compiles directly into `./bloodypi` with no external runtime.

## Architecture (`packages/jobs`)

- **Process runner (`runner`, `session`):** Spawns OS processes via `std.sys.Process`, writes `<state_dir>/jobs/<id>/meta.json`, `pid`, `ready`, and `events.jsonl`, and reaps crashed job directories.
- **Stream spooling (`streams`, `spool`):** Decodes incremental UTF-8 output and stores stdout and stderr in 1 MiB ring buffers (`stdout.ring`, `stderr.ring`) with offset tailing.
- **Job store (`store`):** Persists job directories under `<state_dir>/jobs/` (default `<cwd>/.bloodypi/runtime/jobs/`) with a `.jobs-store.json` version marker.
- **State machine (`jobs`):** Tracks `Starting`, `Running`, `Exited`, `Failed`, `Stopped`, and `TimedOut` transitions and bounded event rings.
- **Watchdog and monitor (`watchdog`, `monitor`):** Polls process liveness, enforces timeout deadlines, and escalates `SIGTERM` to `SIGKILL`.
- **Decisions and wire codecs (`decision`, `wire`, `codec`):** Validates approval requests, verdicts, and `ConcurrentBudget` accounting.
- **Reports and batch supervision (`report`, `serve`):** Formats JSON and human-readable job reports (`receipt.json`, `result.json`) and runs budgeted multi-command batches (`run_batch`).

## Built-in `jobs` tool

The `jobs` tool is registered in `pi_coding_agent.tools.registry` and can be called directly by the model or from Lua inside `bloodmode` via `call_tool("jobs", ...)`.

Supported `action` values:

- `start`: Spawn a background command (`command` required; optional `timeout_ms`, `state_dir`). Returns the job `id`.
- `wait`: Block until job `id` exits or `timeout_ms` elapses.
- `tail`: Read bounded output (`id` required; optional `stream` `"stdout"` or `"stderr"`, `offset`, `max_bytes`).
- `status`: Return the current state and metadata for job `id`.
- `list`: List tracked jobs in `state_dir`.
- `stop`: Terminate a running job `id` with `SIGTERM` followed by `SIGKILL`.
- `close`: Release the in-memory handle for job `id`.
- `serve`: Execute a batch of `commands` under a bounded job budget.

## CLI (`bloodypi jobs`)

Manage background jobs from the terminal with `bloodypi jobs <subcommand>`:

- `bloodypi jobs start <command>`
- `bloodypi jobs list`
- `bloodypi jobs status <id>`
- `bloodypi jobs tail <id>`
- `bloodypi jobs wait <id>`
- `bloodypi jobs stop <id>`
- `bloodypi jobs close <id>`
- `bloodypi jobs serve`
