# pi_agent

Multi-turn agent execution loop, stateful `Agent` facade, pluggable `StreamProvider`, `AgentHooks` lifecycle hooks, `ToolExecutionMode` sequential/parallel batches, streaming `ToolExecutionUpdate` progress, optional JSON Schema argument validation, `ToolResult.usage` rollup, steering and follow-up queues, and lifecycle events.

## Purpose and layer

`pi_agent` sits in the agent-loop layer of the 15-package workspace (`workspace.blood`). It builds on `pi_ai` and `pi_mcp`, and is consumed by `pi_tui`, `pi_durable`, `pi_coding_agent`, and `pi_evals`.

## Dependencies and capability grants

`packages/agent/package.blood` declares five dependencies:

- `pi_schema`
- `pi_ai` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `pi_mcp` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`)
- `http` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `tls` (`source: .Blood`, `caps: [.Fs]`)

Functions in `src/*.blood` declare the following `needs` capabilities:

- `ToolHost` (effect capability for host tool discovery, per-tool execution mode, and cancellable/streaming execution)
- `AgentHooks` (optional effect capability with default `NoopAgentHooks` for `before_tool_call`, `after_tool_call`, `prepare_request`, `prepare_next_turn`, `finish_turn`, `transform_context`, and `convert_to_llm`)
- `StreamProvider` (optional effect capability with default `LiveStreamProvider` delegating to `pi_ai.client.stream_cancellable`)
- `http.Client`
- `std.sys.Clock`
- `std.sys.Env`
- `std.sys.Fs` (required by `LiveStreamProvider` and the default-wired `run_agent_loop`/`run_agent_loop_live`)
- `std.sys.Process`
- `std.tasks.Tasks`

## Source map

The runtime follows [Pi’s agent package](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/agent/src). Blood filenames use underscores. Existing callers still use `pi_agent.loop`, `pi_agent.events` and `pi_agent.retry`.

| Pi source | Blood source | Responsibility |
| --- | --- | --- |
| `index.ts` | `src/lib.blood` | Package entry point |
| `agent.ts` | `src/agent.blood` | Stateful `Agent` facade, `AgentState`, shared input queues, delivery order and retry cancellation |
| `agent-loop.ts` | `src/agent_loop.blood` | Turn boundaries, hook lifecycle (`AgentHooks`), schema validation, sequential/parallel tool batches, `pi_ai.utils.overflow` integration and usage accounting |
| `stream-fn.ts` | `src/stream_fn.blood` | `StreamProvider`-backed provider stream, `ClientIdentity` `User-Agent` headers and per-attempt retry events |
| `proxy.ts` | `src/proxy.blood` | Proxy SSE streaming decoder and cancellable proxy transport (`pi_agent.proxy`) |
| `types.ts` | `src/types.blood`, `src/events.blood` | Configuration, `ToolHost`, `AgentHooks`, `StreamProvider`, `ToolExecutionMode`, hook results, `AgentTurnDecision`, `TurnUpdate`, loop results, event types and JSON encoding |
| Native retry policy | `src/retry.blood` | Backoff and classification of transient stream failures |

The coding-agent runtime owns session persistence. The agent calls `pi_ai` directly via `StreamProvider`, and `src/proxy.blood` provides an opt-in proxy SSE transport for hosted proxy backends.

## Turn and tool events

Each `turn_start` has one `turn_end` before `agent_end`. A failed attempt closes before retry backoff. Cancelling that wait leaves the turn closed. An aborted partial assistant stream produces no tool results.

When a completed assistant message requests several tools, each ID gets one result in request order. Cancellation preserves completed results and gives each remaining call an `Operation aborted` error. Steering, schema validation failures, `before_tool_call` blocks, and truncated arguments also produce explicit errors for calls that cannot run.

In `ToolExecutionMode.Parallel` (when multiple calls exist and none declares `ToolHost.execution_mode(name) == .Sequential`), all calls are prepared sequentially, `ToolExecutionEnd` is emitted as each call finishes, and `ToolResult` messages are emitted in assistant source order. Streaming tools emit `ToolExecutionUpdate` progress events via `ToolHost.execute_streaming` before `ToolExecutionEnd`.

A tool host returns `ToolResult.rejected` when it refuses a call before execution. Executed tools keep their `details` and `durationMs` on the event and transcript, including errors and a measured zero. A skipped or rejected call has no duration. `ToolExecutionEnd.duration_ms` is an `Option<u64>`.

## Regression tests

The `tests` batch in `package.blood` keeps tests and helpers under `scripts/test/`. The [upstream agent-loop cases](https://github.com/earendil-works/pi/blob/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/agent/test/agent-loop.test.ts) use local providers, mock `StreamProvider` layers, and deterministic cancellation in Blood.

| File under `scripts/test/` | Coverage |
| --- | --- |
| `agent_tests.blood` | Concurrent steering, follow-ups, images, turn limits and truncated calls |
| `agent_loop_tests.blood` | Dynamic specs, nested usage, redaction, cancellable dispatch and steering |
| `agent_hooks_tests.blood` | `AgentHooks`, `StreamProvider`, `ClientIdentity`, `ToolExecutionMode`, `ToolExecutionUpdate`, schema validation, overflow delegation and stateful `Agent` facade |
| `proxy_tests.blood` | Proxy SSE event decoding, tool-call JSON streaming, headers, errors and cancellation |
| `turn_lifecycle_tests.blood` | Stream interruption, provider errors and retry cancellation |
| `tool_batch_abort_tests.blood` | Cancellation before dispatch and during a sequential batch |
| `tool_result_roundtrip_tests.blood` | Execution-only timing, zero vs absent duration and nested JSON details |
| `upstream_parity_tests.blood` | `prepare_arguments`, `before_tool_call` arg mutation, `get_api_key`, `missing_tool_error`, `run_tool_call`, `run_agent_loop_continue_with_hooks`, `replace_messages`, `Agent` active-run guards and `peek_queued_messages` |
| `fuzz_tests.blood` | Fuzz invariants for `ProxyDecoder`, `validate_tool_args_json`, `LiveQueues`, and `event_to_json` |
| `utils/loopback.blood` | Shared local HTTP fixtures and request capture |

[Transcript tests](../coding-agent/scripts/test/suite/regressions/agent_transcript_tests.blood) exercise the real tool registry, `get_messages`, saved sessions and terminal cards from the coding-agent layer.

## Check and test

Run from the workspace root.

```bash
./test.sh blood test packages/agent/scripts/test
./test.sh blood test packages/coding-agent/scripts/test/suite/regressions/agent_transcript_tests.blood
./test.sh scripts/test-suite.test.sh
```
