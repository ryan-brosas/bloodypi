# pi_agent

Multi-turn agent execution loop, dynamic per-turn tool dispatch, `ToolResult.usage` rollup, steering and follow-up queues, and lifecycle events.

## Purpose and layer

`pi_agent` sits in the agent-loop layer of the 15-package workspace (`workspace.blood`). It builds on `pi_ai` and `pi_mcp`, and is consumed by `pi_tui`, `pi_durable`, `pi_coding_agent`, and `pi_evals`.

## Dependencies and capability grants

`packages/agent/package.blood` declares three dependencies:

- `pi_ai` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `pi_mcp` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`)
- `http` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)

Functions in `src/*.blood` declare the following `needs` capabilities:

- `ToolHost` (effect capability for host tool discovery and execution)
- `http.Client`
- `std.sys.Clock`
- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Process`
- `std.tasks.Tasks`

## Concept-first module layout

| File | Concept and key exports |
| --- | --- |
| `src/lib.blood` | Package root exporting `ready` |
| `src/events.blood` | Lifecycle event enum and serializer (`AgentEvent`, `event_to_json`) |
| `src/loop.blood` | Multi-turn execution loop (`Config`, `Queues`, `LoopResult`, `is_context_overflow_error`, `run_agent_loop`) refreshing `ToolHost.specs()` on every turn so deferred tools activated by `tool_search` become visible immediately, and rolling up `ToolResult.usage` from nested model calls |
| `src/loop_tests.blood` | Unit tests covering per-turn `ToolHost.specs()` refresh, `ToolResult.usage` rollup, cancellation, and queues |

## Check and test

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check packages/agent/src/lib.blood
blood --db "$DB_DIR" lint packages/agent
blood --db "$DB_DIR" test -k pi_agent
```
