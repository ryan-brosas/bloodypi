# pi_evals

Offline evaluation harness driving `pi_agent.loop` against a loopback HTTP SSE mock server and `MemoryTelemetry`, with markdown and JSON reporting.

## Purpose and layer

`pi_evals` sits at the top evaluation layer of the 15-package workspace (`workspace.blood`). It depends on `pi_ai`, `pi_mcp`, `pi_agent`, `pi_telemetry`, and `http`.

## Dependencies and capability grants

`packages/evals/package.blood` declares five dependencies:

- `pi_ai` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `pi_mcp` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`)
- `pi_agent` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`)
- `pi_telemetry` (`caps: [.Clock]`)
- `http` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)

Functions in `src/*.blood` declare the following `needs` capabilities:

- `http.HostLookup`
- `pi_telemetry.memory.MemoryControl`
- `pi_telemetry.memory.Telemetry`
- `std.sys.Host`
- `std.tasks.Tasks`

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/plan.blood`: Plan and assertion types `EvalAssertion`, `EvalCase`, `EvalPlan`, `clone_assertion`, and `assertion_label`.
- `src/harness.blood`: Evaluation runner and result types `AssertionResult`, `EvalCaseResult`, `EvalRunResult`, and `run_eval_plan`.
- `src/report.blood`: Report formatters `format_markdown_report` and `format_json_report`.
- `src/evals_tests.blood`: Offline evaluation harness tests for scoring, tool-call assertions, and report rendering.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/evals/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_evals
```
