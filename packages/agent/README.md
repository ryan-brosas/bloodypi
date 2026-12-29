# pi_agent

Multi-turn agent execution loop, tool dispatch, steering and follow-up queues, and lifecycle events.

## Purpose and layer

`pi_agent` sits in the agent-loop layer of the 12-package workspace (`workspace.blood`). It builds on `pi_ai` and `pi_mcp`, and is consumed by `pi_tui`, `pi_durable`, `pi_coding_agent`, and `pi_evals`.

## Dependencies and capability grants

`packages/agent/package.blood` declares three dependencies:

- `pi_ai` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `pi_mcp` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`)
- `http` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)

Functions in `src/*.blood` declare the following `needs` capabilities:

- `ToolHost` (effect capability for host tool execution)
- `http.Client`
- `std.sys.Clock`
- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Process`
- `std.tasks.Tasks`

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/events.blood`: Lifecycle event enum and serializer `AgentEvent` and `event_to_json`.
- `src/loop.blood`: Execution loop types and entry points `Config`, `Queues`, `LoopResult`, `is_context_overflow_error`, and `run_agent_loop`.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/agent/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_agent
```
