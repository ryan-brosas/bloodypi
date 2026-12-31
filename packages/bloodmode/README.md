# pi_bloodmode

Native Blood Lua 5.1 codemode execution engine with full `codemode.md` parity, typed host/worker runtime protocol, deterministic replay sessions, branch-scoped store, `models.*` bridge, worker concurrency gate, CAS mesh, SQLite WAL index, persistent actors, BM25 memory, and detached durable tasks.

## Purpose and layer

`pi_bloodmode` sits in the execution and orchestration layer of the 15-package workspace (`workspace.blood`). It depends on `pi_ai`, `pi_jobs`, and `pi_durable` (plus stdlib `lua`, `bsqlite`, `sql`, and `fuzzy`), and is consumed by `pi_coding_agent` for the built-in `bloodmode` tool and `bloodypi bloodmode` CLI.

`packages/bloodmode/src/` is runtime-only. All unit, integration, fuzz, and parity tests live under `packages/bloodmode/scripts/test/` (configured via the `tests` batch in `packages/bloodmode/package.blood`).

## Dependencies and capability grants

`packages/bloodmode/package.blood` declares 7 dependencies:

- Workspace packages: `pi_ai` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`), `pi_jobs` (`caps: [.Clock, .Env, .Fs, .Process]`), and `pi_durable` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`).
- Stdlib packages: `fuzzy`, `lua`, `bsqlite` (`caps: [.Clock, .Fs, .Stdio]`), and `sql` (`caps: [.Clock]`).

## Algebraic services

`pi_bloodmode` defines three `shareable service` boundaries implemented by host callers such as `pi_coding_agent`:

| Service | Module | Responsibility |
| --- | --- | --- |
| `CodemodeHostBridge` | `src/codemode_exec.blood` | Executes host tools (`call_tool`), waits for connecting MCP namespaces (`wait_pending_namespace`), and refreshes the tool catalog (`refresh_catalog`) |
| `ModelBridge` | `src/models_bridge.blood` | Queries chat/image/classifier catalogs (`get_models_of_type`, `get_available_of_type`, `get_model_of_type`) and runs `classify` and `generate_images` behind a max-4 concurrency semaphore (`ModelRunner`) |
| `WorkerGate` | `src/workers.blood` | Enforces process-wide FIFO worker admission via `LiveWorkerGate` and `WorkerPool` (`PI_CODEMODE_MAX_WORKERS`, default 2, 60 s wait cap) |

## Concept-first module layout

### Codemode execution engine and runtime

| File | Concept and key exports |
| --- | --- |
| `src/codemode_exec.blood` | Main script execution engine (`CodemodeHostBridge`, `CodemodeExecOptions`, `CodemodeExecResult`, `execute_codemode_script`, `BloodmodeSandbox.execute_codemode`) |
| `src/source.blood` | Strict line-1-only `-- @options:` and `// @options:` parser (`ScriptOptions`, `ParsedScript`, `parse_script_source`, `DEFAULT_MAX_OUTPUT_TOKENS`, `CODEMODE_SOURCE_GRAMMAR`) |
| `src/runtime/protocol.blood` | Typed host<->worker JSON message protocol mirroring upstream `codemode/src/runtime/protocol.ts` (`WorkerRequest`, `WorkerResponse`, `HostCall`, `encode_request`/`decode_request`, `encode_response`/`decode_response`) |
| `src/runtime/replay.blood` | Deterministic replay session mirroring upstream `codemode` replay semantics (`DeterministicClock`, seeded `XorShift64`, seq-ordered `ReplayLog`, `ReplaySession`, `deliver`, `fingerprint`, `on_idle`) |
| `src/prelude.blood` | Embedded Lua 5.1 prelude (`LUA_PRELUDE_SOURCE`) providing `tools.*`, `text`, `image`, `console`, `print`, `exit`, `store`, `load`, `api`, `ALL_TOOLS`, `searchTools`, `describeTool`, `describeNamespace`, `models.*`, `parallel`, and `all_settled` |
| `src/discovery.blood`, `src/declarations.blood`, `src/names.blood` | Compact TypeScript declarations (`render_declarations`), fuzzy and nested tool/namespace lookup (`DiscoveryCatalog`, `answer_api`, `search_tools`, `describe_tool`, `describe_namespace_json`), and identifier normalization |
| `src/models_bridge.blood` | `ModelBridge`, `NullModelBridge`, `ModelRunner` (`MAX_CONCURRENT_MODEL_CALLS = 4`), strict validation, and usage/cost rollup |
| `src/workers.blood` | `WorkerGate`, `LiveWorkerGate`, `WorkerPool`, `AdmitResult`, `configured_max_workers`, and `is_recursive_codemode_tool` |
| `src/store.blood` | Branch-scoped staged store (`ScriptStore`, `StoreWrites`, `MAX_STORE_VALUE_CHARS = 262_144`, `MAX_STORE_TOTAL_CHARS = 1_048_576`) |
| `src/output.blood`, `src/image.blood`, `src/lua_json.blood` | Output collector with hard caps (`HARD_MAX_OUTPUT_CHARS = 16_777_216`, `HARD_MAX_OUTPUT_ITEMS = 100_000`), head+tail truncation and spilling, magic-byte image validation (`ImageTempWriter`), and lossless Lua/JSON conversion |
| `src/sandbox.blood`, `src/budget.blood`, `src/policy.blood`, `src/repair.blood` | `BloodmodeSandbox` (`execute_lua`, `execute_pipeline`), `CODEMODE_VM_MEMORY_BYTES` (`268_435_456` B / 256 MiB), `BudgetTracker`, `ToolPolicy`, `RepeatGuard`, and guest Lua repair/diagnostics (`repair_guest_lua`, `diagnose_lua_error`) |

### Persistent runtime, mesh, actors, memory, and tasks

| File | Concept and key exports |
| --- | --- |
| `src/mesh_cas.blood`, `src/storage_kernel.blood` | Atomic disk-backed CAS store (`put`, `get`, `delete`), dead-PID stale-lock reaping, decision persistence, and linearizable revision transitions |
| `src/index_db.blood` | SQLite WAL-mode `IndexDb` storing conversations, actors, mailboxes, memory notes, and decision metadata |
| `src/actors.blood` | `ActorRegistry`, `ActorBudgetLedger`, persistent mailboxes (`send_message`, `recv_messages`), steering, stop, and `valid_while` |
| `src/memory.blood`, `src/recall_lex.blood`, `src/entropy_form.blood` | Persistent `MemoryStore` with BM25 + fuzzy ranking (`rank_tools`), TTL filtering, and JSON normal-form compaction (`entropy_compact`) |
| `src/tasks.blood` | Detached `TaskRunner` bridging `pi_jobs` and `pi_durable` WAL checkpoints (`tasks_start`, `tasks_status`, `tasks_tail`, `tasks_stop`, `tasks_wait`) |
| `src/audit.blood`, `src/exec_limits.blood`, `src/shell_subset.blood`, `src/lib.blood` | `AuditLog`, `ResultCache`, execution limits, shell subset parser, and package facade (`new_sandbox`, `parse_script_source`, `new_worker_pool`, `new_memory_store`, `new_task_runner`) |

### Tests (`scripts/test/`)

All tests live under `packages/bloodmode/scripts/test/`:
- `codemode_parity_tests.blood`, `bloodmode_runtime_tests.blood`, `runtime_replay_tests.blood`, `codemode_exec_tests.blood`, `sandbox_tests.blood`
- `mesh_cas_tests.blood`, `index_db_tests.blood`, `storage_kernel_tests.blood`
- `actors_tests.blood`, `audit_tests.blood`, `budget_tests.blood`, `entropy_form_tests.blood`, `exec_limits_tests.blood`, `lib_tests.blood`, `policy_tests.blood`, `recall_lex_tests.blood`, `shell_subset_tests.blood`

## Check and test

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check packages/bloodmode/src/lib.blood
blood --db "$DB_DIR" lint packages/bloodmode
blood --db "$DB_DIR" test packages/bloodmode/scripts/test
```
