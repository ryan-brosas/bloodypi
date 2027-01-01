# pi_evals

Offline evaluation harness driving `pi_agent.loop` against a loopback HTTP SSE mock server and `MemoryTelemetry`, paired alternating experiment planning, v3 paired statistical reporting, CLI JSON/JSONL artifact persistence, and MCP lab scenario catalog parsing.

## Purpose and layer

`pi_evals` sits at the top evaluation layer of the 15-package workspace (`workspace.blood`). It depends on `pi_ai`, `pi_mcp`, `pi_agent`, `pi_telemetry`, and `http`.

`packages/evals/src/` is runtime-only. All tests live under `packages/evals/scripts/test/` (configured via the `tests` batch in `packages/evals/package.blood`).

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
- `std.sys.Fs`
- `std.sys.Host`
- `std.tasks.Tasks`

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/plan.blood`: Plan and assertion types (`EvalAssertion`, `EvalCase`, `EvalPlan`, `clone_assertion`, `assertion_label`), paired variant planning (`EvalVariant`, `PlannedEvalTask`, `build_alternating_plan`, `build_alternating_discovered_plan`), and discovered-case parsing (`DiscoveredEvalCase`, `parse_discovered_cases_json`).
- `src/harness.blood`: Offline evaluation runner and result types (`AssertionResult`, `EvalCaseResult`, `EvalRunResult`, `run_eval_plan`).
- `src/report.blood`: Markdown/JSON run reports (`format_markdown_report`, `format_json_report`) and paired v3 comparison reports (`ObservationOutcome`, `ObservationRecord`, `BlockedPairRecord`, `PairedCaseComparison`, `PairedReportV3`, `compute_paired_report`, `format_paired_report_text`, `encode_paired_report_json`, `encode_observation_json`, `decode_observation_json`).
- `src/cli.blood`: Eval artifact persistence (`ProtocolArtifact`, `compute_protocol_digest`, `write_protocol_json`, `write_expected_runs_json`, `append_observation_jsonl`, `load_observations_jsonl`).
- `src/lab.blood`: MCP lab scenario and catalog types (`LabToolSpec`, `LabCatalogServer`, `LabCatalogSelection`, `LabScenario`, `parse_lab_catalog_json`, `lab_server_namespace`, `load_lab_catalog_dir`).
- `scripts/test/evals_tests.blood`: Offline harness, alternating planner, paired v3 report, CLI artifact persistence, and lab catalog tests.

## Check and test

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check packages/evals/src/lib.blood
blood --db "$DB_DIR" lint packages/evals
blood --db "$DB_DIR" test packages/evals/scripts/test
```
