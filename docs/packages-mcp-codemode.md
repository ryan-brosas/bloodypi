# Packages, skills, MCP, bloodmode, and security

`bloodypi` supports git-backed packages, Markdown skills and prompt templates, trust-gated persistent stdio and HTTP MCP servers, deferred `tool_search` discovery, a native Lua 5.1 `bloodmode` codemode runtime, and ancestor-walk project trust gating.

## Package manager

Manage packages via CLI subcommands or directly in `settings.json` under `"packages"`:

- `bloodypi install <source> [-l|--local]`: Add `<source>` to `~/.bloodypi/agent/settings.json` (or `<cwd>/.bloodypi/settings.json` with `-l` or `--local`). If `<source>` is a git URL (`git:`, `https://`, `http://`, `ssh://`, or `git@`), `bloodypi` shallow-clones it (`git clone --depth 1`) into `~/.bloodypi/agent/git/<slug>`.
- `bloodypi remove <source> [-l|--local]` (or `bloodypi uninstall`): Remove `<source>` from global or local `settings.json`.
- `bloodypi list`: List all global and local packages.
- `bloodypi update [source...]`: Run `git pull --ff-only` in each cloned git package directory.

## Skills and prompt templates

Resource loading, YAML frontmatter, skills validation, prompt template expansion, and system prompt assembly live in `packages/coding-agent/src/core/resources/lib.blood`, `src/utils/frontmatter.blood` and `src/core/{skills,prompt_templates,system_prompt}.blood`. Skill collision tests use `packages/coding-agent/scripts/test/fixtures/skills/` and `packages/coding-agent/scripts/test/fixtures/skills-collision/`.

### Skills

Skills are Markdown files with YAML frontmatter containing a required `description` (and optional `name` and `disable-model-invocation` boolean):

```markdown
---
name: my-skill
description: When to load this skill.
---
Instructions for the agent.
```

`bloodypi` discovers skills from `<dir>/<name>/SKILL.md` and `<dir>/*.md` (and paths passed via `--skill`). Project-local skill directories require project trust. Collisions follow first-wins precedence (`project > user > package`). Visible skills are listed in `<available_skills>` in the system prompt so the agent can read them with the `read` tool when needed. Disable discovery with `--no-skills` (`-ns`).

### Prompt templates

Prompt templates are `.md` files with optional YAML frontmatter (`description`) stored in:

- Global: `~/.bloodypi/agent/prompts/*.md`
- Project: `<cwd>/.bloodypi/prompts/*.md` (requires project trust)
- Extra paths: `--prompt-template <path>`

Project templates override global templates with the same filename stem. Invoke a template by typing `/<template-name> [args...]` in the editor or print mode. Template bodies support positional argument substitution (`$1`, `$2`, `$@`, `$ARGUMENTS`). Disable discovery with `--no-prompt-templates` (`-np`).

## Context files (`AGENTS.md` and `CLAUDE.md`)

By default, `bloodypi` loads `~/.bloodypi/agent/AGENTS.md` and walks from the filesystem root down to `<cwd>`, loading `AGENTS.md` (or `CLAUDE.md` if `AGENTS.md` is absent) in each directory. Disable this with `--no-context-files` (`-nc`).

## MCP servers (`mcp.json`)

Validate `mcp.json` against `packages/coding-agent/src/core/schemas/mcp.blood` with `bloodypi schemas validate mcp <file>`. Runtime loading in `packages/coding-agent/src/extensions/mcp/config.blood` (`parse_mcp_json_into`) runs `pi_schema` validation alongside typed decoding to surface structural warnings without duplicating decoder errors.

`bloodypi` loads Model Context Protocol servers from:

- Global: `~/.bloodypi/agent/mcp.json`
- Project: `<cwd>/.mcp.json` and `<cwd>/.bloodypi/mcp.json` (never read or started when the project is untrusted)

Servers are defined under `"mcpServers"` using either persistent `stdio` (`command`, `args`, `env`, `cwd`) or HTTP (`url`, `headers`), with optional `enabled`, `exposure`, `tools` (per-tool exposure overrides), `timeoutMs`, `description`, `instructions`, and `aliases`:

```json
{
	"mcpServers": {
		"filesystem": {
			"command": "npx",
			"args": ["-y", "@modelcontextprotocol/server-filesystem", "."],
			"exposure": "codemode"
		},
		"remote-docs": {
			"url": "https://example.com/mcp",
			"headers": {
				"Authorization": "Bearer ${TOKEN}"
			},
			"exposure": "deferred",
			"tools": {
				"search_docs": "direct",
				"admin_*": "hidden"
			}
		}
	}
}
```

### Transports, secrets, and lifecycle

- **Persistent stdio (`PersistentStdioClient`).** Spawns one child process per stdio server and keeps it alive across JSON-RPC calls, with explicit `reconnect` and `shutdown` when `AgentServices` closes.
- **HTTP transport (`HttpMcpClient`).** Sends the server-selected `MCP-Protocol-Version` on requests after initialization, including session deletion. Configured headers cannot override this value. Interpolated credentials stay wrapped in `std.Redacted<str>`.
- **Secret interpolation (`interpolate_secret`).** `${VAR}` placeholders in stdio `env` and HTTP `headers` resolve from the process environment into `std.Redacted<str>` values so secrets never appear in logs or diagnostics.
- **Connecting namespaces (`NamespaceRegistry`).** Concurrent startup registers each server as connecting (`NamespaceState`). When a script or tool call targets a connecting namespace, `wait_for_namespace` waits up to `60,000` ms (`MAX_NAMESPACE_WAIT_MS`) for readiness and refreshes the tool catalog.
- **Tool exposure (`McpExposure`).** Each server defaults to `codemode` when codemode is enabled and `deferred` when `codemode.mode` is `off`. Per-tool overrides in `tools` support exact names (highest precedence) and `*` globs for `codemode`, `deferred`, `direct`, or `hidden`.
- **Connection lifecycle and dispatch (`connection.blood`, `dispatch.blood`, `runtime.blood`).** `packages/coding-agent/src/extensions/mcp/connection.blood` handles environment capture, auth header resolution, and per-server connection outcomes (`ServerConnectOutcome`, `connect_one_server`). `packages/coding-agent/src/extensions/mcp/dispatch.blood` handles stdio and HTTP tool calls and MCP resource requests (`call_stdio_tool`, `call_http_tool`).
- **Discovery.** Both transports [follow cursors](../packages/mcp/README.md#discovery) for tools, resources and templates. A tool from a later page is callable by its qualified name. Concurrent startup publishes all namespace states together after installing the clients and their tool lists. A failed tool list fails that server’s connection. A resource query for one server reports a failed page. An unfiltered query can still return complete results from other servers.
- **MCP resources.** Connected servers expose `list_mcp_resources`, `list_mcp_resource_templates`, and `read_mcp_resource` (`packages/coding-agent/src/extensions/mcp/resources.blood`).
- **CLI, TUI, and conformance verification.** Run `bloodypi mcp list`, `bloodypi mcp status`, `bloodypi mcp tools [server]`, `bloodypi mcp call <qualified_name> [args_json]`, `bloodypi mcp resources [server]`, or `/mcp` in the TUI. Disable MCP with `--no-mcp`. Run `python3 ./packages/coding-agent/scripts/run-mcp-conformance.py --bin ./bloodypi` to check 24 scenarios across 3 MCP revisions against `packages/coding-agent/scripts/mcp-conformance-baseline.json` (98/98 checks passing, 0 regressions).

## Deferred tool discovery (`tool_search`)

The built-in `tool_search` tool discovers deferred built-in and MCP tools without loading every schema into the initial prompt:

- Accepts `query` (required), optional `namespace`, `limit` (default `8`), and `activate` (default `true`).
- Ranks searchable tools using BM25 plus fuzzy matching (`pi_bloodmode.registry.recall_lex.rank_tools`).
- When `activate` is `true`, activates matching tools in `ToolCatalog` (`InProcessToolCatalog` and `SharedToolCatalog`). `pi_agent.loop` refreshes `ToolHost.specs()` on every turn, so activated tool schemas appear immediately on the next model turn.

## Native `bloodmode` codemode and Fabric runtime (`pi_bloodmode`)

`packages/bloodmode` (see [packages/bloodmode/README.md](../packages/bloodmode/README.md)) and `packages/coding-agent/src/extensions/codemode/` (`lib.blood`, `exec.blood`, `fabric.blood`, `hooks.blood`, `memory_source.blood`, `models.blood`, `store.blood`, `output.blood`, `mesh.blood`, `memory.blood`, `actors.blood`, `tasks.blood`, `tool.blood`) provide a native Lua 5.1 codemode execution engine and structured Fabric runtime with no Node.js or external runtime. `PiSessionMemorySource` (`memory_source.blood`) implements `PortableMemorySource` over BloodyPi session directories, and `hooks.blood` wires `project_guidance_for_prompt`, `speculate_stream_delta`, and `run_fabric_compaction`.

### Script options and execution controls

- **Line-1 `@options` directive (`packages/bloodmode/src/exec/source.blood`).** Scripts may start on line 1 with `-- @options: {...}` or `// @options: {...}`. The parser accepts both camelCase (`maxOutputTokens`, `timeoutMs`) and snake_case (`max_output_tokens`, `timeout_ms`) keys, for example `-- @options: {"maxOutputTokens": 4000, "timeoutMs": 30000}` or `-- @options: {"max_output_tokens": 4000, "timeout_ms": 30000}`. Placing `@options:` on line 2 or later, repeating a key, mixing camelCase and snake_case aliases for the same option, passing unknown keys, or omitting a script body fails before worker admission.
- **Read-only `π` payloads (`packages/bloodmode/src/exec/source.blood`).** Callers may pass up to `128` string payload entries (`1,048,576` characters per value, `4,194,304` characters total) validated by `validate_payloads`. `rewrite_pi_payload_ident` rewrites standalone `π` references outside Lua strings and comments into `_G["π"]` without shifting line numbers.
- **Codemode modes and inline budget.** Set `codemode.mode` in `settings.json` or pass `--codemode-mode <off|on|only>`.
  - `off` disables codemode execution; MCP servers default to `deferred` exposure.
  - `on` (default) enables `bloodmode` alongside direct built-in tools; MCP servers default to `codemode` exposure.
  - `only` routes workspace and MCP tool execution through `bloodmode`.
  Configure the inline byte budget with `codemode.inlineBudget` or `--codemode-inline-budget <n>`.
- **Worker concurrency and memory limits (`packages/bloodmode/src/exec/workers.blood`, `packages/bloodmode/src/exec/budget.blood`).** Process-wide `LiveWorkerGate` enforces `PI_CODEMODE_MAX_WORKERS` (fallback `BLOODYPI_CODEMODE_MAX_WORKERS`, default `2`) using a FIFO queue with a `60,000` ms (`min(timeoutMs, 60_000)`) wait cap. Each Lua 5.1 VM enforces a `256 MiB` (`268,435,456` B) memory cap (`CODEMODE_VM_MEMORY_BYTES`) and a `10,000,000`-step default budget (`CODEMODE_DEFAULT_MAX_STEPS`).
- **Hard output caps and spilling (`packages/bloodmode/src/exec/output.blood`).** `OutputCollector` enforces hard caps of `16,777,216` characters (`16 MiB`) and `100,000` emitted items. Formatted output applies head-and-tail truncation to fit `maxOutputTokens` (default `10,000` tokens) and spills full output to a temporary file when truncated.
- **Zero-VM bypass, crash journal, and deadlines (`packages/bloodmode/src/exec/{bypass,journal,deadline}.blood`).** `detect_zero_vm_call` routes single direct tool-call snippets through `ActionRegistry`, approvals, and output budgets without starting a Lua VM. `ExecJournal` writes intent-before-effect CRC-32 and SHA-256 hash-chained crash journals (`pi-fabric.durable-journal.v1`). `HumanWaitDeadlinePause` pauses execution timers during human-wait operations under verified deadline bounds.

### Lua script globals (`packages/bloodmode/src/exec/prelude.blood`)

Scripts running under `execute_codemode_script` or `ExecutionService` receive a read-only Lua 5.1 environment:

- **`tools.*` and `pi.*` proxies.** `tools.*` invokes enabled built-in and MCP tools with fuzzy and nested namespace lookup (for example `tools.read({ path = "README.md" })` or `tools.github.list_issues({ repo = "org/app" })`), plus Fabric helpers (`tools.providers`, `tools.catalog`, `tools.list`, `tools.search`, `tools.describe`, `tools.call`, `tools.progress`, `tools.models`). `pi.*` provides shorthand argument normalization for core tools (`read`, `write`, `edit`, `bash`, `grep`, `find`, `ls`). Calling a connecting MCP namespace waits for readiness and refreshes `ALL_TOOLS`. Recursive calls to `bloodmode` or `codemode` fail under `is_recursive_codemode_tool` and `ToolPolicy`.
- **Read-only `π` and `payloads`.** Exposes validated string payloads without copying large inputs inline into Lua source.
- **Output and early exit.** `text(value)`, `image(value)` (magic-byte verified and deduplicated to temporary files via `ImageTempWriter` in `packages/bloodmode/src/exec/image.blood`), `console.log`, `console.info`, `console.warn`, `console.error`, `console.debug`, `print(...)`, script `return` values, and `exit()` for clean early termination.
- **Branch-scoped `store(key, value)` and `load(key)` (`packages/bloodmode/src/exec/store.blood`, `packages/coding-agent/src/extensions/codemode/store.blood`).** Staged in memory during a run with limits of `262,144` characters per value (`MAX_STORE_VALUE_CHARS`) and `1,048,576` characters total (`MAX_STORE_TOTAL_CHARS`). Passing `nil` deletes a key. Writes commit to the session tree as a `custom` entry (`customType: "codemode-store"`) only when the script succeeds, and replay strictly along the active branch.
- **Discovery helpers (`packages/bloodmode/src/registry/discovery.blood`).** `api(...)`, `ALL_TOOLS`, `searchTools(query, opts)`, `describeTool(name)`, and `describeNamespace(name)` inspect available and connecting namespaces and return compact TypeScript declarations.
- **Model calls (`packages/bloodmode/src/exec/models.blood`, `packages/coding-agent/src/extensions/codemode/models.blood`).** `models.getModelsOfType(type, provider)`, `models.getAvailableOfType(type, provider)`, `models.getModelOfType(type, provider, id)`, `models.classify(model, context)`, and `models.generateImages(model, context, options)` call configured image and classifier models through `CatalogModelBridge` using `std.Redacted` credentials. `ModelRunner` caps concurrency at `4` in-flight calls (`MAX_CONCURRENT_MODEL_CALLS`) and rolls token usage and cost into `ToolResult.usage` and session `Usage` entries.
- **Fabric provider namespaces and combinators.** Scripts access `mcp.*`, `mesh.*`, `state.*`, `schema.*`, `decisions.*`, `programs.*`, `memory.*` (including `memory.walk`), `compact.*`, `agents.*`, `components.*`, `cache.*`, `thinking.*`, `prewalk.*`, `tasks.*`, and `extensions.*`, alongside `parallel(calls)`, `all_settled(calls)`, `workflow.{agent,parallel,pipeline,configure,phase,item,event,log,budget}`, `council.run`, and `rlm.query`.

### Structured Fabric domains (`packages/bloodmode/src/`)

Runtime state persists under `<cwd>/.bloodypi/runtime` (overridable with `--state-dir` or `state_dir`). The built-in `bloodmode` tool supports direct `action` dispatch and `steps` pipelines over the 22-domain `pi_bloodmode` architecture:

- **Configuration and migrations (`packages/bloodmode/src/config/`).** `FabricConfig` supports trust-gated loading, sequential v0-to-v4 migrations (`migrate_config_document`), atomic persistence with damaged-JSON quarantine (`load_fabric_config_detailed`, `save_fabric_config`), and `pi_schema` validation (`fabric_config_schema`).
- **Action registry, approvals, and scope (`packages/bloodmode/src/registry/`, `packages/bloodmode/src/protocol/`).** `ActionRegistry` and `ActionDispatcher` route calls through `ToolPolicy`, `RepeatGuard` (warns at 3 identical runs and blocks at 6), closed-world `CapabilityAuthorityStore`, fail-closed `PrincipalScope` attenuation, `ProviderBindings` and single-use `ProviderTicketTable`, `ApprovalBridge` and `ApprovalController` (with `ActionPolicyHooks` and `PermissionQueue`), and `ThinkingController` bounds.
- **Components and prompt guidance (`packages/bloodmode/src/components/`).** `ComponentSupervisor` manages the 7-state `ComponentState` lifecycle and rolling replacement. `ComponentLoader` applies declarative `ComponentPlan` diffs under revision CAS. `FabricEffectScope` checks `ResourceEffect` conflicts and runs LIFO `InverseAction` unwinding. `GuidanceRegistry` projects bounded model guidance slots through verified destination routing.
- **Mesh CAS, topic events, schedules, grants, and SQLite index (`packages/bloodmode/src/mesh/`).** `MeshStore` coordinates atomic CAS KV persistence in `mesh.json` (`cas.blood`) with tombstone bounding and heartbeat directory locking (`lock.blood`), append-only JSONL topic logs and due-time scheduled event materialization (`events.blood`), `std.Redacted` SHA-256 external publish grants (`grants.blood`), and WAL-mode `IndexDb` in `index.sqlite` (`index_db.blood`).
- **Decisions and escalations (`packages/bloodmode/src/decisions/`).** `DecisionStore` persists decisions over `mesh.cas` with CAS retry, multi-hop `EscalationChain` clock advancement (`advance_for_clock`), holder authorization (`authorize_holder`), self-approval refusal (`is_self_approval`), and headless approval request builders.
- **Protocol-v2 state and Schema enforce (`packages/bloodmode/src/state/`, `packages/bloodmode/src/schema/`).** `StateStore` maintains pending-to-committed head proofs under reserved `state/*` keys, counts token-level decision complexity for Blood, TypeScript, and JavaScript (`complexity.blood`), and issues single-use bound SHA-256 verification certificates (`verify.blood`). `SchemaController` (`hypothesize`, `verify`, `commit`, `abort`) captures workspace SHA-256 fingerprints (`fingerprint.blood`) and atomic before-images (`transaction.blood`), rolls back on outside drift, and refuses blocked tools in enforce mode.
- **Saved programs (`packages/bloodmode/src/programs/`).** `ProgramStore` stores content-addressed `Candidate`, `Promoted`, and `Retired` programs with SHA-256 tamper verification (`verify_program_digest`) and human-only promotion. `ProgramRunGuard` enforces depth and budget caps, cycle detection, `pi_schema` input validation, and attenuated `PrincipalScope` derivation.
- **Session-JSONL memory recall, paging, and notes (`packages/bloodmode/src/memory/`).** `MemoryEngine` reads Pi JSONL v3 sessions through `PortableMemorySource` (`FsMemorySource` on disk), reconstructs active or all-branch lineage (`lineage.blood`), indexes derived Cache V6 hot shards and cold digests for BM25 recall (`index.blood`), and serves lossless multi-page `expand_session_jsonl`, `outline_session_jsonl`, and `HistoryPager` reads (`expand.blood`). `MemoryStore` (`notes.blood`) stores tagged notes with TTL filtering, BM25 search via `registry/recall_lex.blood`, and compaction via `entropy/compact.blood`.
- **Deterministic compaction (`packages/bloodmode/src/compaction/`).** `CompactionController` performs LLM-free context compaction using calibrated token budgets, pressure bands, orphan-repaired tool-span normalization (`normalize.blood`), protected dialogue and failure-ledger projections (`projections.blood`), verified span-safe cut selection (`compute_cut`), and byte-identical UTF-8 rendering capped at 32 KiB (`render.blood`).
- **Speculative PTC (`packages/bloodmode/src/speculation/`).** `StreamSpeculator` combines `PartialCodeFieldExtractor` (incremental JSON `"code"` streaming with a 2 MiB buffer cap), pure-Blood Lua 5.1 `LuaScanner` (compile-time literal calls only, with namespace taint tracking), fail-closed `parse_safe_readonly_bash`, `SpeculationGate` (Tier-A allowlist, opt-in Tier-B MCP allowlist, disabled when policy hooks are active), and take-once `SpeculationStore` with `FreshnessStamp` stat checks and mutation-epoch invalidation.
- **Participants, worktrees, and prewalk (`packages/bloodmode/src/actors/`, `packages/bloodmode/src/prewalk/`).** `ActorRegistry`, `BudgetAdmissionController`, and `MailboxQueue` manage per-actor spend ledgers, bounded mailboxes, steering, `valid_while` conditions, and host-event routing. `ParticipantDirectory` and `FabricControlPlane` coordinate incarnation-fenced federated leases. `WorktreeManager` plans managed Git worktrees with Linux and Docker `/proc/self/mountinfo` bind-mount removal guards. `PrewalkController` gates mutations behind validated plans and detects shell-induced workspace drift (`PrewalkDriftTracker`).
- **Residency, sharded daemon, and detached tasks (`packages/bloodmode/src/daemon/`).** `DaemonCoordinator` manages resident `owner.json` ownership with PID-namespace stale takeover and crash-conservative `ResidencySpool` (`residency.blood`), constant-time SHA-256 `DaemonIpcGate` (`ipc.blood`), per-shard `pi_durable` WAL checkpoints in `ShardPool` (`shard.blood`), and detached background execution via `TaskRunner` (`tasks.blood`) bridging `pi_jobs` and `pi_durable`.
- **Prompt-cache warming leases (`packages/bloodmode/src/cache/`).** `observe_prompt_cache` tracks cache hit, miss, read, and write counters; `CacheLeaseManager` manages time-bounded warming leases fenced by active and foreground tool-set SHA-256 digests.
- **Audit Trace V1, Entropy Metric v3, and guest Lua repair (`packages/bloodmode/src/audit/`, `packages/bloodmode/src/entropy/`, `packages/bloodmode/src/storage/`, `packages/bloodmode/src/exec/repair.blood`).** `FabricTraceRecorder` emits secret-free Execution Trace V1 records with 16 KiB inline envelopes and scratch sidecar spill (`sidecar.blood`), separate from opt-in `FabricAssessmentTraceV1` timings and cost (`assessment.blood`). `EntropyMeter`, `derive_normal_form_plan`, and `RepairTable` measure tool schema entropy and promote safe catalog-digest-bound repairs. `repair_guest_lua` and `diagnose_lua_error` normalize guest Lua syntax errors.
- **Verified policy kernels (`packages/bloodmode/src/verified/`).** Sixteen pure zero-I/O modules implement 37 upstream policy kernels, 3 daemon statecharts, `deadline_delay`, `accepts_expansion_page`, and `exec_limits`, checked by 11 test suites in `packages/bloodmode/scripts/test/verified/` including 140 broken-mutant refutations via `verify.breaks`.
- **CLI subcommands (`packages/coding-agent/src/cli/bloodmode.blood`) and stress verification.** Run `bloodypi bloodmode <subcommand>` from the terminal:
  - `eval <script>` (supports `--payloads`, `--timeout-ms`, `--max-output-tokens`, `--display`, `--max-calls`, `--format`, `--state-dir`) and `declarations`
  - `mesh <get|put|delete|publish|read|scheduled|unschedule|grant|grants|revoke>`
  - `memory <put|get|search|delete|compact|recall|expand|outline|sessions>`
  - `actors <list|send|recv|steer|stop|[id]>` and `tasks <status|tail|stop|wait>`
  - `config <show|validate>` and `decisions <list|get|raise|answer|escalate|cancel>`
  - `state <get|transition|history|complexity|verify|goal|check-goal>` and `schema <status|hypothesize|verify|commit|abort>`
  - `programs <save|list|get|promote|retire>` and `components <list|status|graph|describe|plan|apply|reconcile>`
  - `compact <status|pressure|request|carry|cancel>`, `entropy`, and `daemon <status>`
  Stress-test multi-process CAS contention, dead-PID lock reaping, WAL concurrency, and detached tasks with `python3 ./.agents/skills/verify-bloodypi/scripts/verify-fabric-stress.py --bin ./bloodypi`.

## Project trust (`trust.json`, `config trust`, `/trust`, and `--approve`)

Project-local resources in `<cwd>/.bloodypi/` and `<cwd>/.mcp.json` (settings, MCP configs, skills, prompts, themes, and project `SYSTEM.md`) are gated by `ProjectTrustStore` (`packages/coding-agent/src/core/trust.blood`), which resolves canonical ancestor entries in `~/.bloodypi/agent/trust.json` alongside global `defaultProjectTrust` (`ask`, `trust`, or `untrust`):

- Pass `-a` or `--approve` on the CLI to trust the current project for that run.
- Pass `-na` or `--no-approve` to ignore all project-local configuration.
- Run `bloodypi config trust <status|allow|deny|clear> [path]` from the CLI.
- Run `/trust` in the TUI to open `TrustPicker` and persist your trust decision for `<cwd>` in `trust.json`.

## Containerization and security

- **Native binary with explicit capabilities.** `bloodypi` compiles to a single native binary with no JS or TS runtime. Every Blood function declares explicit `needs { ... }` capabilities (`std.sys.Fs`, `std.sys.Process`, `http.Client`) and isolates host collaborators behind algebraic `layer` boundaries.
- **Credential protection.** API keys, OAuth tokens, and interpolated MCP secrets are wrapped in `std.Redacted<str>` in memory so they cannot be printed or logged accidentally.
- **Terminal hazard sanitization.** TUI rendering checks untrusted text with `terminal.has_term_hazard` and strips dangerous escape sequences via `terminal.sanitize`.
- **Containerized runs.** When running `bloodypi` inside a container, mount only the target workspace, set `BLOODYPI_AGENT_DIR` (or mount `~/.bloodypi/agent` read-only with `--no-session`), and pass provider keys via environment variables rather than baking `auth.json` into images.
