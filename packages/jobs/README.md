# pi_jobs

Native Blood 0.0.30 job runner, stream spooler, state machine, watchdog, and supervision package (`packages/jobs`).

## Modules

- `time` — timeout parsing, duration formatting, and deadline budgets.
- `text` — code-point slicing, line wrapping, ANSI stripping, and ASCII helpers.
- `result` & `print` — `ErrInfo`, `CoreResult<T>`, and deterministic JSON string quoting.
- `codec` & `wire` — bounded JSON codecs and decision request/verdict wire validation.
- `streams` & `spool` — incremental UTF-8 replacement decoder and 1 MiB ring-buffer spooling with offset tailing.
- `store` — disk-backed job store under `<state_dir>/jobs/` with `.jobs-store.json` version marker.
- `jobs` — job state machine (`Starting`, `Running`, `Exited`, `Failed`, `Stopped`, `TimedOut`), metadata, event ring, and read plans.
- `decision` — decision/approval requests, verdicts, and `ConcurrentBudget` accounting.
- `monitor` & `watchdog` — process liveness polling, bounded watch framing, and `SIGTERM` -> `SIGKILL` escalation.
- `report` — structured JSON and human-readable job reports.
- `serve` — JSONL framer and budgeted batch runner.
- `runner` & `session` — OS process spawning, waiting, tailing, stopping, listing, and crash reaping via `std.sys.Process`, `std.sys.Fs`, and `std.sys.Clock`.

## Tests

Runtime sources under `src/` contain no tests. All tests live in the leaf `tests` batch under `packages/jobs/scripts/test/`:

- `scripts/test/jobs_tests.blood` — unit and real-process integration tests covering `pi_jobs` readiness, timeouts, text/codec/wire helpers, stream/spool ring buffers, store safety, state machine, supervision, detached lifecycle, NDJSON serve loop, and watchdog.

## Check, lint, and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-jobs-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/jobs
blood --db "$DB" test packages/jobs/scripts/test
blood --db "$DB" test --release packages/jobs/scripts/test
```
