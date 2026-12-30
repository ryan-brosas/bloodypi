# pi_durable

Event-sourced durable conversation entries, document snapshots and deltas, task state machines, WAL storage, and harness policies.

## Purpose and layer

`pi_durable` sits in the execution, durability, and object-hosting layer of the 15-package workspace (`workspace.blood`). It depends on `pi_ai`, `pi_agent`, and `pi_telemetry`.

## Dependencies and capability grants

`packages/durable/package.blood` declares three workspace dependencies:

- `pi_ai` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `pi_agent` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`)
- `pi_telemetry`

Functions in `src/*.blood` declare the following `needs` capability:

- `std.sys.Fs` (used by `WalStorage` for append-only JSONL persistence and replay)

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/errors.blood`: Error types and helpers `DurableError`, `error_message`, and `clone_error`.
- `src/entries.blood`: Conversation entry types `EntryKind`, `CompactionReason`, `ToolDiagnostic`, `EntryRecord`, `system_entry`, `user_entry`, `assistant_entry`, `tool_result_entry`, `compaction_entry`, `reset_entry`, `encode_entry_jsonl`, `decode_entry_jsonl`, and `active_context_entries`.
- `src/documents.blood`: Durable document specs and replay `DocScope`, `DocHistory`, `DocFork`, `DocSpec`, `DocAddress`, `DocFamily`, `DeltaOp`, `DocSnapshot`, `DocDelta`, `should_checkpoint`, `apply_delta_ops`, `replay_document`, `encode_doc_snapshot_jsonl`, `decode_doc_snapshot_jsonl`, `encode_doc_delta_jsonl`, and `decode_doc_delta_jsonl`.
- `src/tasks.blood`: Task state machine `TaskStatus`, `SignalDeliveryResult`, `TimerSpec`, `Signal`, `TaskRecord`, `new_task`, `start_task`, `wait_for_signal`, `deliver_signal`, `check_timer_expired`, `complete_task`, `fail_task`, `encode_task_jsonl`, and `decode_task_jsonl`.
- `src/storage.blood`: In-memory and WAL storage `WalRecord`, `MemStorage`, `WalStorage`, `WalStorage.open`, `WalStorage.replay_idempotent`, `WalStorage.create_conversation`, `WalStorage.append_entry`, `WalStorage.upsert_task`, `WalStorage.save_doc_snapshot`, and `WalStorage.save_doc_delta`.
- `src/harness.blood`: Policies and turn state `RetryPolicy`, `CompactionPolicy`, `ProgressPolicy`, `HarnessPolicy`, `TurnPhase`, `AgentDoc`, `AgentDoc.begin_turn`, `AgentDoc.record_usage`, `AgentDoc.record_retry`, `AgentDoc.complete_turn`, and `AgentDoc.apply_compaction`.
- `src/durable_tests.blood`: Conformance tests for errors, entries, documents, tasks, WAL recovery, and harness policies.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/durable/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_durable
```
