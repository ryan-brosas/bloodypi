# pi_durable

Event-sourced durable sessions, storage backends (memory, JSONL WAL, SQLite), task scheduling, DAG dependencies, signals, timers, transcript/view projection, hook registry, usage ledger, and storage conformance.

## Purpose and layer

`pi_durable` sits in the execution, durability, and object-hosting layer of the 15-package workspace (`workspace.blood`). It depends on `pi_ai`, `pi_agent`, `pi_telemetry`, and `bsqlite`.

## Dependencies and capability grants

`packages/durable/package.blood` declares:

- `pi_ai` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `pi_agent` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`)
- `pi_telemetry`
- `bsqlite` (`source: .Blood`, `caps: [.Clock, .Fs, .Stdio]`)

Runtime I/O functions in `src/` declare explicit `needs { std.sys.Fs }` for JSONL WAL and SQLite storage.

## Source layout and exports

`packages/durable/src/` is 100% runtime-only. All tests live under `packages/durable/scripts/test/`.

- `src/lib.blood` (`pi_durable`): Package root exporting `ready`.
- `src/errors.blood` (`pi_durable.errors`): `DurableError`, `error_message`, `clone_error`.
- `src/ids.blood` (`pi_durable.ids`): Monotonic time-ordered ULID-like `IdGenerator`, `next_id`, `is_valid_id`, `extract_timestamp_ms`, and identity checks (`IdentityKind`, `identity_problem`, `check_identity`).
- `src/signals.blood` (`pi_durable.signals`): `SignalRecord`, `SignalSendOutcome`, `SignalInbox` (`send`, `send_record`, `pending`, `consume`, `consume_kind`, `peek_kind`).
- `src/timers.blood` (`pi_durable.timers`): `TimerEntry`, `TimerQueue` (`schedule`, `schedule_simple`, `cancel`, `cancel_for_owner`, `next_deadline_ms`, `fire_due`).
- `src/entries.blood` (`pi_durable.entries`): Conversation entry types (`EntryKind`, `CompactionReason`, `ToolDiagnostic`, `EntryRecord`), builders, JSONL codec, and `active_context_entries`.
- `src/documents.blood` (`pi_durable.documents`): Document specs, families, snapshots, delta ops, checkpoint policy, replay, and JSONL codecs.
- `src/tasks.blood` (`pi_durable.tasks`): Task state machine (`TaskStatus`, `TaskRecord`, `TimerSpec`, `Signal`), transitions, and JSONL codecs.
- `src/session/lib.blood` (`pi_durable.session`): Transactional `DurableSession`, `SessionTx`, `CommitChange`, `CommitWatch`, `CommitWatchRecord`, `CommitResult` with atomic `commit`, `rollback`, `rewind_to`, and `fork`.
- `src/storage.blood` (`pi_durable.storage`): `WalRecord`, `MemStorage`, and `WalStorage` (append-only JSONL WAL with crash-safe torn-tail recovery and idempotent replay).
- `src/storage/memory.blood` (`pi_durable.storage.memory`): Modular entry point (`open`, `open_read_only`).
- `src/storage/jsonl.blood` (`pi_durable.storage.jsonl`): Modular JSONL WAL entry point (`open`, `encode_record`, `decode_record`).
- `src/storage/sqlite.blood` (`pi_durable.storage.sqlite`): `SqliteStorage` backed by `bsqlite` with versioned `schema_migrations` (`durable_conversations`, `durable_entries`, `durable_docs`, `durable_doc_deltas`, `durable_tasks`, `durable_meta`), `open_file`, `open_file_read_only`, `open_memory`, `append_entry`, `load_entries`, `save_doc`, `save_doc_delta`, `load_doc`, `load_doc_state`, `upsert_task`, `load_task`, `load_tasks`, `close`.
- `src/harness.blood` (`pi_durable.harness`): `RetryPolicy`, `CompactionPolicy`, `ProgressPolicy`, `HarnessPolicy`, `TurnPhase`, and `AgentDoc`.
- `src/harness/scheduler.blood` (`pi_durable.harness.scheduler`): `DurableScheduler` driving `Pending` -> `Running` -> `Parked` -> `Completed`/`Failed`/`Cancelled` with timer/signal wakeups and `restart_limit` crash-loop protection.
- `src/harness/task_graph.blood` (`pi_durable.harness.task_graph`): `TaskGraph` DAG (`add_node`, `add_edge`, `ready_nodes`, `has_cycle`, `topological_order`, `mark_done`, `downstream_of`).
- `src/harness/transcript.blood` (`pi_durable.harness.transcript`): `ConversationTranscript`, `TranscriptItem`, and `ToolCallProjection`.
- `src/harness/view.blood` (`pi_durable.harness.view`): `ConversationView`, `ParkedTaskSummary`, `project_conversation_view`, and `project_conversation_view_with_scheduler`.
- `src/harness/registry.blood` (`pi_durable.harness.registry`): `HarnessHookRegistry` with named lifecycle hooks (`before_tool`, `after_tool`, `after_run`, `on_yield`, `on_run_end`).
- `src/harness/usage.blood` (`pi_durable.harness.usage`): `UsageLedger` and `durable_telemetry_schema()` built with `pi_telemetry.schema`.
- `src/testing/storage_conformance.blood` (`pi_durable.testing.storage_conformance`): Shared storage conformance suite running against `MemStorage`, `WalStorage`, and `SqliteStorage`.

## Tests

- `scripts/test/durable_tests.blood`: Core readiness, IDs, errors, entries, documents, tasks, WAL recovery, and harness policy tests.
- `scripts/test/session_tx_tests.blood`: Transactional commit, rollback, atomic validation failure, rewind, fork, and `CommitWatch` tests.
- `scripts/test/harness_scheduler_tests.blood`: Scheduler lifecycle, `restart_limit`, `TaskGraph`, timers, signals, `ConversationTranscript`/`ConversationView`, `HarnessHookRegistry`, `UsageLedger`, and `durable_telemetry_schema` tests.
- `scripts/test/storage_conformance_tests.blood`: Shared storage conformance suite against `MemStorage`, `WalStorage`, and `SqliteStorage` (in-memory and file DB with reopen durability).

## Check, lint, and test

```bash
DB=$(mktemp -d /var/tmp/blood-durable-XXXX)
TMPDIR=/var/tmp blood --db "$DB" check
TMPDIR=/var/tmp blood --db "$DB" lint packages/durable
TMPDIR=/var/tmp blood --db "$DB" test packages/durable/scripts/test
TMPDIR=/var/tmp blood --db "$DB" test --release packages/durable/scripts/test
```
