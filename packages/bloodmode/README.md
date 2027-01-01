# pi_bloodmode

Native Blood Lua 5.1 codemode execution engine and structured Fabric runtime. It pairs `codemode.md` parity with 22 domain modules, six algebraic host services, 37 verified policy kernels, and a layout-checked test tree.

## Purpose and layer

`pi_bloodmode` sits in the execution and orchestration layer of the 15-package workspace (`workspace.blood`). It depends on `pi_schema`, `pi_telemetry`, `pi_ai`, `pi_jobs`, and `pi_durable` alongside standard-library packages `fuzzy`, `lua`, `bsqlite`, and `sql`, with `verify` in `test_deps`. `pi_coding_agent` consumes `pi_bloodmode` for the built-in `bloodmode` tool, `tool_search` ranking, and the `bloodypi bloodmode` CLI.

`packages/bloodmode/src/` is runtime-only and enforces exact 1:1 path-to-namespace domain directories across 22 domain groups (21 subdirectories plus root `src/lib.blood`, 116 runtime `.blood` files). All unit, formal `verify`, fuzz, parity, and integration tests live under `packages/bloodmode/scripts/test/` (configured via the `tests` batch in `packages/bloodmode/package.blood`) and are checked by `packages/bloodmode/scripts/check-layout.py`.

## Dependencies and capability grants

`packages/bloodmode/package.blood` declares 9 runtime dependencies plus `verify` in `test_deps`:

- Workspace packages (5): `pi_schema`, `pi_telemetry` (`caps: [.Clock]`), `pi_ai` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`), `pi_jobs` (`caps: [.Clock, .Env, .Fs, .Process]`), and `pi_durable` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`, `allow_ffi: true`).
- Standard-library packages (4): `fuzzy`, `lua`, `bsqlite` (`caps: [.Clock, .Fs, .Stdio]`), and `sql` (`caps: [.Clock]`).
- Test-only dependency: `verify` (`source: .Blood`).

## Internal layered architecture (L0 to L5)

`src/` organizes its 22 domain groups bottom-up into six internal layers plus the root entry point `src/lib.blood`. `src/verified/` imports no other `pi_bloodmode` domain and performs no filesystem, process, or network I/O; `packages/bloodmode/scripts/check-layout.py` enforces this boundary.

| Layer | Domains | Role and boundary notes |
| --- | --- | --- |
| Root | `src/lib.blood` | Package readiness entry point (`pi_bloodmode.ready`) |
| L0 | `verified/`, `protocol/`, `storage/`, `config/` | Pure zero-I/O policy kernels (`verified/`), canonical protocol contracts (`protocol/`), mode-0600 file and scratch helpers (`storage/`), and trust-gated `FabricConfig` (`config/`, imports `protocol/` only) |
| L1 | `audit/`, `entropy/`, `compaction/`, `cache/` | Execution Trace V1 and 16 KiB sidecar spill (`audit/`), Entropy Metric v3 and 4-rule normal-form compiler (`entropy/`, shares `ExecutionOutcome` and `NormalFormWitness` types with `audit/`), deterministic LLM-free compaction (`compaction/`), and prompt-cache warming leases (`cache/`) |
| L2 | `mesh/`, `decisions/`, `programs/`, `state/`, `schema/` | CAS KV, topic events, schedules, redacted grants, and SQLite WAL `IndexDb` (`mesh/`), multi-hop escalation `DecisionStore` (`decisions/`), content-addressed `ProgramStore` (`programs/`), protocol-v2 `StateStore` (`state/`), and opt-in `SchemaController` enforce transactions (`schema/`) |
| L3 | `registry/`, `components/` | Authoritative `ActionRegistry`, approvals, closed-world `CapabilityAuthority`, provider bindings, `ToolPolicy`, `RepeatGuard`, discovery, declarations, and BM25 lexical recall (`registry/`), plus 7-state `ComponentSupervisor`, `ComponentLoader`, `FabricEffectScope`, and `GuidanceRegistry` (`components/`) |
| L4 | `memory/` | `PortableMemorySource`, `FsMemorySource`, `MemoryEngine`, Pi JSONL v3 active-lineage walks, derived Cache V6 recall, lossless paged expansion, and `MemoryStore` notes |
| L5 | `exec/`, `speculation/`, `actors/`, `prewalk/`, `daemon/` | Unified Lua 5.1 `ExecutionService`, `ZeroVmBypass`, crash-safe `ExecJournal`, deadlines, and `ReplaySession` (`exec/`), streaming speculative PTC (`speculation/`, calls `exec.shell_subset.parse`), actors, budgets, topology, and worktrees (`actors/`), plan-gated mutation handoff and drift tracking (`prewalk/`), and sharded `DaemonCoordinator`, residency, IPC auth, and detached `TaskRunner` (`daemon/`) |

## Algebraic services

`pi_bloodmode` isolates host-supplied capabilities behind six `shareable service` boundaries (plus `ActionPolicyHookService` alongside `ApprovalBridge` in `src/registry/approval.blood`, and the local `ToolBridge` service in `src/exec/sandbox.blood`). Host callers such as `pi_coding_agent` supply concrete `layer` implementations.

| Service | Module and namespace | Default layer | Responsibility |
| --- | --- | --- | --- |
| `CodemodeHostBridge` | `src/exec/lib.blood` (`pi_bloodmode.exec`) | None (caller-provided) | Executes host tools (`call_tool`), waits for connecting MCP namespaces (`wait_pending_namespace`), and refreshes the tool catalog (`refresh_catalog`) |
| `ModelBridge` | `src/exec/models.blood` (`pi_bloodmode.exec.models`) | None (`NullModelBridge` available) | Queries chat, image, and classifier catalogs (`get_models_of_type`, `get_available_of_type`, `get_model_of_type`) and runs `classify` and `generate_images` behind the max-4 `ModelRunner` semaphore |
| `WorkerGate` | `src/exec/workers.blood` (`pi_bloodmode.exec.workers`) | None (`LiveWorkerGate` available) | Enforces process-wide FIFO worker admission (`reserve`, `release`) via `WorkerPool` (`PI_CODEMODE_MAX_WORKERS`, default 2, 60 s wait cap) |
| `PortableMemorySource` | `src/memory/lib.blood` (`pi_bloodmode.memory`) | `EmptyMemorySource` (`FsMemorySource` available) | Lists sessions (`list_sessions`), loads JSONL session snapshots (`load_session`), and authorizes memory operations (`authorize`) |
| `ApprovalBridge` | `src/registry/approval.blood` (`pi_bloodmode.registry.approval`) | `DenyApprovalBridge` | Evaluates interactive or headless approval prompts (`request_approval`); pairs with `ActionPolicyHookService` (default `NoopPolicyHookService`, `evaluate_hooks`) |
| `ActionDispatcher` | `src/registry/lib.blood` (`pi_bloodmode.registry`) | `NullActionDispatcher` | Dispatches an action (`dispatch`) after `ActionRegistry` completes policy, authority, repair, normalization, schema validation, and approval checks |

## Domain module layout (src/)

| Domain | Files | Concept and key exports |
| --- | --- | --- |
| Root | `src/lib.blood` | Package readiness entry point (`pi_bloodmode.ready`) |
| `verified/` | `src/verified/{lib,storage,exec_limits,authority,lifecycle,provider,resources,policy,grants,speculation,compaction,context,execution,actor_name,prompt_guidance,daemon}.blood` | Pure zero-I/O policy kernels and statecharts: `VERIFIED_NAT_MAX`, `Interner`, `storage_transition`, `validate_revision`, `binding_step`, `capability_authority_step`, `provider_ticket_step`, `resource_scope`, `resource_conflict`, `resource_groups`, `compaction_cut`, `summary_allocation`, `user_staleness`, `failure_ledger`, `mesh_grant_take`, `speculation_admission`, `speculation_check`, `speculation_accounting`, `actor_name`, `budget_admission`, `output_ceiling`, `human_wait_admission`, `deadline_delay`, `prompt_guidance`, 15 scalar kernels in `policy.blood`, 4 daemon decision kernels, 3 daemon statecharts, and `exec_limits` predicates |
| `config/` | `src/config/{lib,migrations,persistence,schema}.blood` | `FabricConfig`, loadout modes (`LoadoutMode`, `CodemodeProfile`), v0-to-v4 migrations (`migrate_config_document`), trust-gated atomic loading and damaged-JSON quarantine (`load_fabric_config_detailed`, `save_fabric_config`), and `pi_schema` validation (`fabric_config_schema`, `validate_fabric_config_json`) |
| `protocol/` | `src/protocol/{lib,capability,events,scope,thinking,worker}.blood` | Canonical `ActionRef`, `ActionDescriptor`, `RiskTier`, `EffectFootprint`, `CommittedCapabilityView`, `ActivityStore`, `PrincipalScope` (`normalize_scope`, `derive_scope`, `scope_covers`), `ThinkingBounds` and `ThinkingController`, and host-to-worker JSON protocol (`WorkerRequest`, `WorkerResponse`, `HostCall`) |
| `storage/` | `src/storage/{lib,retention,scratch}.blood` | Artifact path validation, canonical JSON hashing (`stable_json_encode`, `stable_json_hash`), atomic mode-0600 file helpers, managed scratch pool (`create_scratch`, `sweep_scratch`), and run artifact age retention (`sweep_expired_runs`: 6 h temp, 24 h one-shot, 7 d actor archives) |
| `audit/` | `src/audit/{lib,trace,sidecar,assessment}.blood` | Bounded `AuditLog`, deterministic `ResultCache`, secret-free Execution Trace V1 (`FabricTraceRecorder`, `FabricExecutionTraceV1`), 16 KiB inline envelope cap and scratch sidecar spill (`create_persisted_execution_details`, `read_audit_sidecar`, `FailureProgress`), and opt-in `FabricAssessmentTraceV1` (`AssessmentRecorder`) |
| `entropy/` | `src/entropy/{lib,normal_form,repairs,compact}.blood` | Entropy Metric v3 (`EntropyMeter`, `measure_entropy`, `CompiledSurfaceV2`), static 4-rule normal-form compiler (`derive_normal_form_plan`, `NormalFormWitness`), catalog-digest-invalidated repairs (`RepairTable`, `classify_rejection`, `promote_repair`), and structural compaction (`CompactConfig`, `entropy_compact`) |
| `mesh/` | `src/mesh/{lib,cas,lock,events,grants,index_db}.blood` | `MeshStore` facade, atomic CAS store with dead-PID lock reaping (`put`, `get`, `delete`), heartbeat directory locking (`acquire`, `refresh_heartbeat`), append-only JSONL topic events and due-time schedules (`publish`, `schedule`, `materialize_due_events`), `std.Redacted` SHA-256 external grants (`create_grant`, `publish_with_grant`), and SQLite WAL `IndexDb` |
| `decisions/` | `src/decisions/{lib,model,authority}.blood` | Durable `DecisionStore` over `mesh.cas` with CAS retry, multi-hop escalation (`EscalationChain`, `advance_for_clock`), holder authorization (`authorize_holder`, `authorize_answer`), self-approval refusal (`is_self_approval`), and headless approval builders |
| `programs/` | `src/programs/{lib,digest,runner}.blood` | Content-addressed `ProgramStore` (`Candidate`, `Promoted`, `Retired`), canonical SHA-256 digests (`compute_program_digest`, `verify_program_digest`), human-only promotion, and nested `ProgramRunGuard` with depth caps, cycle detection, `pi_schema` input checks, and scope attenuation |
| `memory/` | `src/memory/{lib,lineage,index,expand,notes}.blood` | `PortableMemorySource`, `FsMemorySource`, `MemoryEngine`, Pi JSONL v3 lineage walks (`parse_session_jsonl`, `reconstruct_lineage`), derived Cache V6 hot shards and cold digests (`MemoryCacheV6`), lossless paged expansion and `HistoryPager` (`expand_session_jsonl`, `outline_session_jsonl`), and persistent `MemoryStore` notes |
| `registry/` | `src/registry/{lib,approval,authority,bindings,policy,discovery,declarations,names,recall_lex}.blood` | Authoritative `ActionRegistry` and `ActionDispatcher`, `ApprovalBridge`, `ApprovalController`, `ActionPolicyHooks`, `PermissionQueue`, closed-world `CapabilityAuthorityStore`, `ProviderBindings` and `ProviderTicketTable`, `HostPolicy`, `ToolPolicy`, `RepeatGuard`, `DiscoveryCatalog` (`answer_api`), TypeScript declaration rendering (`render_declarations`), identifier normalization, and BM25 plus fuzzy ranking (`rank_tools`) |
| `components/` | `src/components/{lib,loader,effect_scope,guidance}.blood` | 7-state `ComponentState` and staged `ComponentSupervisor`, declarative `ComponentPlan` and `ComponentLoader` transactions, LIFO `FabricEffectScope` with `ResourceEffect` conflict checks and `InverseAction` unwinding, and `GuidanceRegistry` with verified prompt destination routing |
| `state/` | `src/state/{lib,head,complexity,verify}.blood` | Protocol-v2 world-model `StateStore` (`get`, `transition`, `history`, `complexity`, `verify`, `goal`, `check_goal`), pending-to-committed head CAS proofs (`advance_pending_head`, `mark_head_committed`), token-level decision complexity counter (`count_blood`, `count_ts_js`), and symlink-contained evidence and single-use SHA-256 certificates (`evaluate_evidence`, `issue_certificate`) |
| `schema/` | `src/schema/{lib,fingerprint,transaction}.blood` | Opt-in `SchemaController` (`hypothesize`, `verify`, `commit`, `abort`) enforcing single-use certificates and blocked-tool refusal (`is_action_allowed_in_enforce_mode`), bounded workspace SHA-256 fingerprinting (`fingerprint_workspace`), and atomic before-image capture, drift check, rollback, and quarantine journaling (`capture_before_images`, `restore_before_images`) |
| `compaction/` | `src/compaction/{lib,normalize,projections,render}.blood` | Deterministic LLM-free `CompactionController`, pressure bands and calibrated budgets (`evaluate_pressure`, `plan_calibrated_budget`, `compute_cut`), orphan-repaired tool-span normalization (`normalize_entries`, `repair_orphans`), protected dialogue and failure-ledger projections, and byte-identical 32 KiB UTF-8 summary rendering (`render_summary`) |
| `exec/` | `src/exec/{lib,sandbox,source,prelude,lua_json,budget,output,image,store,models,workers,repair,shell_subset,replay,bypass,deadline,journal}.blood` | Unified `ExecutionService` and `execute_codemode_script`, `BloodmodeSandbox`, line-1 `@options` (camelCase and snake_case) and `π` payload validator (`parse_script_source`, `validate_payloads`, `rewrite_pi_payload_ident`), embedded Fabric plus codemode Lua 5.1 prelude, lossless Lua-JSON codec, `BudgetTracker`, `OutputCollector`, `ImageTempWriter`, branch-scoped `ScriptStore`, `ModelBridge` and `ModelRunner`, `WorkerGate` and `LiveWorkerGate`, guest Lua repair, `shell_subset.parse`, `ReplaySession`, `ZeroVmBypass`, `HumanWaitDeadlinePause`, and CRC-32 plus SHA-256 crash-safe `ExecJournal` |
| `speculation/` | `src/speculation/{lib,partial_json,lua_scanner,safe_bash,store}.blood` | `SpeculationGate` and `StreamSpeculator`, incremental streaming JSON `"code"` extractor (`PartialCodeFieldExtractor`), Lua 5.1 literal-call scanner with namespace tainting (`LuaScanner`), fail-closed read-only bash classifier (`parse_safe_readonly_bash`), and take-once `SpeculationStore` with `FreshnessStamp` stat checks and epoch invalidation |
| `actors/` | `src/actors/{lib,budget,mailbox,topology,worktree}.blood` | `ActorRegistry` and `ActorBudgetLedger`, spend-ledger `BudgetAdmissionController` and `ExecutionSemaphore`, bounded `MailboxQueue` with `ValidWhilePolicy` and `HostEventRouter`, federated `ParticipantDirectory` and incarnation-fenced `FabricControlPlane`, and managed Git `WorktreeManager` with Linux and Docker bind-mount removal safety guards |
| `prewalk/` | `src/prewalk/{lib,handoff,drift}.blood` | `PrewalkController`, plan-gated mutation handoff and return compaction contract (`validate_prewalk_plan`, `plan_return_compaction`), and bounded filesystem stat drift tracking (`PrewalkDriftTracker`) |
| `daemon/` | `src/daemon/{lib,residency,ipc,shard,tasks}.blood` | Sharded `DaemonCoordinator` and `MonitorRegistry`, resident `owner.json` takeover and `ResidencySpool` (`claim_resident_owner`, `ResidentIdleController`), constant-time SHA-256 `DaemonIpcGate` with `ApprovalCoordinator` and `UiPromptCoordinator`, `ShardPool` with per-shard `pi_durable` WAL checkpoints, and detached `TaskRunner` |
| `cache/` | `src/cache/{lib,leases}.blood` | Prompt-cache hit, miss, read, and write observation (`observe_prompt_cache`, `evaluate_idle_warming_eligibility`) and tool-set-fenced `CacheLeaseManager` (`compute_tool_fence_digest`) |

## Verified policy kernels and formal tests

The 16 pure modules in `src/verified/` implement all 37 upstream policy kernels, 3 daemon statecharts (`daemon_approval_step`, `daemon_idle_step`, `daemon_ui_prompt_step`), `deadline_delay`, `accepts_expansion_page`, `exec_limits`, and checked natural-number and `Interner` utilities.

Eleven test suites under `scripts/test/verified/` verify these kernels (32 tests total: 12 boundary and fuzz tests in `storage_tests.blood` and `exec_limits_tests.blood` plus 20 formal `verify` tests across 9 `*_verify_tests.blood` suites). The `verify` suites run exhaustive `verify.Spec` state-space exploration, `Spec.linearizable` concurrent history checks, `verify.Temporal` liveness and deadlock-freedom checks, `verify.property` codec and numeric proofs, and 140 broken-mutant refutations via `verify.breaks`:

| Verify suite (`scripts/test/verified/`) | Coverage | `verify.breaks` mutants |
| --- | --- | --- |
| `storage_verify_tests.blood` | `storage_transition` exhaustive state space and concurrent linearizability | 6 |
| `lifecycle_verify_tests.blood` | 6-phase `binding_step` reachability, 19 step laws, and `Closing` liveness | 7 |
| `authority_verify_tests.blood` | `capability_authority_step` 2-step child-use and release-use safety plus unbounded laws | 4 |
| `provider_verify_tests.blood` | `provider_ticket_step` replay refusal, temporal consumption, and string codec property | 5 |
| `resources_verify_tests.blood` | `resource_scope`, `resource_conflict`, and `resource_groups` UTF-16 and 64-name caps | 11 |
| `compaction_verify_tests.blood` | `compaction_cut` statechart absorption plus `summary_allocation`, `user_staleness`, and `failure_ledger` | 12 |
| `grants_speculation_verify_tests.blood` | `mesh_grant_take` FSM and codec plus `speculation_admission`, `speculation_check`, and `speculation_accounting` | 20 |
| `daemon_verify_tests.blood` | 3 daemon statecharts (13 mutants) plus 4 daemon decision kernels (27 mutants) | 40 |
| `policy_verify_tests.blood` | 14 scalar policy kernels (15 mutants), `actor_name`, `budget_admission`, `execution`, and `prompt_guidance` (20 mutants), plus IEEE-754 `ordered_f64_words` and `VERIFIED_NAT_MAX` properties | 35 |

## Layout checker and mirrored tests (scripts/test/)

`packages/bloodmode/scripts/check-layout.py` validates five structural rules across `packages/bloodmode`:

1. `src/` contains `src/lib.blood` and domain subdirectories only, with no flat root modules and no test files; `scripts/test/` contains only `*_tests.blood` or test helper files.
2. Every runtime file declares the exact 1:1 `pi_bloodmode.<domain>[.<module>]` namespace matching its path, with no duplicate namespaces.
3. Every runtime and test `.blood` file begins on line 1 with a `//` ownership comment.
4. No `TODO` or `FIXME` markers and no raw `api_key: Option<str>` declarations appear in runtime or test files (use `std.Redacted`).
5. Files under `src/verified/` never import upper `pi_bloodmode` domains or reference `std.sys.Fs`, `std.sys.Process`, or `http`.

Tests mirror the 22 runtime domains under `packages/bloodmode/scripts/test/`:

- Root: `lib_tests.blood`
- `verified/`: `authority_verify_tests.blood`, `compaction_verify_tests.blood`, `daemon_verify_tests.blood`, `exec_limits_tests.blood`, `grants_speculation_verify_tests.blood`, `lifecycle_verify_tests.blood`, `policy_verify_tests.blood`, `provider_verify_tests.blood`, `resources_verify_tests.blood`, `storage_tests.blood`, `storage_verify_tests.blood`
- `config/`: `config_tests.blood`, `migrations_tests.blood`, `persistence_tests.blood`, `schema_tests.blood`
- `protocol/`: `events_tests.blood`, `protocol_tests.blood`, `scope_tests.blood`, `thinking_tests.blood`
- `storage/`: `retention_tests.blood`, `scratch_tests.blood`
- `audit/`: `assessment_tests.blood`, `audit_tests.blood`, `sidecar_tests.blood`, `trace_tests.blood`
- `entropy/`: `compact_tests.blood`, `entropy_metric_tests.blood`, `normal_form_tests.blood`, `repairs_tests.blood`
- `mesh/`: `cas_tests.blood`, `events_tests.blood`, `grants_tests.blood`, `index_db_tests.blood`, `lock_tests.blood`, `store_tests.blood`
- `decisions/`: `authority_tests.blood`, `model_tests.blood`, `store_tests.blood`
- `programs/`: `digest_tests.blood`, `runner_tests.blood`, `store_tests.blood`
- `memory/`: `expand_paging_tests.blood`, `index_recall_tests.blood`, `lineage_tests.blood`, `notes_tests.blood`
- `registry/`: `action_registry_tests.blood`, `approval_tests.blood`, `authority_tests.blood`, `bindings_tests.blood`, `policy_tests.blood`, `recall_lex_tests.blood`
- `components/`: `effect_scope_tests.blood`, `guidance_tests.blood`, `loader_tests.blood`, `supervisor_tests.blood`
- `state/`: `complexity_tests.blood`, `head_tests.blood`, `state_tests.blood`, `verify_tests.blood`
- `schema/`: `fingerprint_tests.blood`, `schema_tests.blood`, `transaction_tests.blood`
- `compaction/`: `compaction_tests.blood`, `normalize_tests.blood`, `projections_tests.blood`, `render_tests.blood`
- `exec/`: `budget_tests.blood`, `bypass_tests.blood`, `codemode_exec_tests.blood`, `codemode_parity_tests.blood`, `deadline_tests.blood`, `fabric_prelude_tests.blood`, `journal_tests.blood`, `replay_tests.blood`, `runtime_tests.blood`, `sandbox_tests.blood`, `shell_subset_tests.blood`
- `speculation/`: `lua_scanner_tests.blood`, `partial_json_tests.blood`, `safe_bash_tests.blood`, `store_tests.blood`
- `actors/`: `actors_tests.blood`, `budget_tests.blood`, `mailbox_tests.blood`, `topology_tests.blood`, `worktree_tests.blood`
- `prewalk/`: `drift_tests.blood`, `prewalk_tests.blood`
- `daemon/`: `coordinator_tests.blood`, `ipc_tests.blood`, `residency_tests.blood`, `shard_tests.blood`
- `cache/`: `cache_leases_tests.blood`
- `integration/`: `fabric_e2e_tests.blood` (6 cross-layer real-runtime E2E integration tests)

Run `python3 packages/bloodmode/scripts/check-layout.py` from the repository root to verify current source and test file counts (116 runtime `.blood` files and 95 test `.blood` files).

## Check, lint, and test

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
python3 packages/bloodmode/scripts/check-layout.py
blood --db "$DB_DIR" check packages/bloodmode
blood --db "$DB_DIR" lint packages/bloodmode
blood --db "$DB_DIR" test packages/bloodmode/scripts/test
```

Run the partitioned workspace suite that includes `pi_bloodmode` tests with:

```bash
./test.sh scripts/test-suite.sh other
```
