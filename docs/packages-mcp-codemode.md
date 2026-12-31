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
- Ranks searchable tools using BM25 plus fuzzy matching (`pi_bloodmode.recall_lex.rank_tools`).
- When `activate` is `true`, activates matching tools in `ToolCatalog` (`InProcessToolCatalog` / `SharedToolCatalog`). `pi_agent.loop` refreshes `ToolHost.specs()` on every turn, so activated tool schemas appear immediately on the next model turn.

## Native `bloodmode` codemode runtime (`pi_bloodmode`)

`packages/bloodmode` and `packages/coding-agent/src/extensions/codemode/` (`lib.blood`, `exec.blood`, `models.blood`, `store.blood`, `output.blood`, `mesh.blood`, `memory.blood`, `actors.blood`, `tasks.blood`) provide a native Lua 5.1 codemode execution engine with no Node.js or external runtime.

### Script options and execution controls

- **Line-1 `@options` directive (`source.blood`).** Scripts may start on line 1 with `-- @options: {"maxOutputTokens": 4000, "timeoutMs": 30000}` or `// @options: {...}`. Placing `@options:` on any later line, passing unknown keys, or omitting a script body fails before worker admission.
- **Codemode modes and inline budget.** Set `codemode.mode` in `settings.json` or pass `--codemode-mode <off|on|only>`.
  - `off` disables codemode execution; MCP servers default to `deferred` exposure.
  - `on` (default) enables `bloodmode` alongside direct built-in tools; MCP servers default to `codemode` exposure.
  - `only` routes workspace and MCP tool execution through `bloodmode`.
  Configure the inline byte budget with `codemode.inlineBudget` or `--codemode-inline-budget <n>`.
- **Worker concurrency and memory limits (`workers.blood`, `budget.blood`).** Process-wide `LiveWorkerGate` enforces `PI_CODEMODE_MAX_WORKERS` (fallback `BLOODYPI_CODEMODE_MAX_WORKERS`, default `2`) using a FIFO queue with a `60,000` ms (`min(timeoutMs, 60_000)`) wait cap. Each Lua 5.1 VM enforces a `256 MiB` (`268,435,456` B) memory cap (`CODEMODE_VM_MEMORY_BYTES`) and a `10,000,000`-step default budget (`CODEMODE_DEFAULT_MAX_STEPS`).
- **Hard output caps and spilling (`output.blood`).** `OutputCollector` enforces hard caps of `16,777,216` characters (`16 MiB`) and `100,000` emitted items. Formatted output applies head+tail truncation to fit `maxOutputTokens` (default `10,000` tokens) and spills full output to a temp file when truncated.

### Lua script globals (`prelude.blood`)

Scripts running under `execute_codemode_script` receive a read-only Lua 5.1 environment:

- **`tools.*` proxy.** Invokes enabled built-in and MCP tools with fuzzy and nested namespace lookup (for example `tools.read({ path = "README.md" })` or `tools.github.list_issues({ repo = "org/app" })`). Calling a connecting MCP namespace waits for readiness and refreshes `ALL_TOOLS`. Recursive calls to `bloodmode` or `codemode` are blocked by `is_recursive_codemode_tool` and `ToolPolicy`.
- **Output and early exit.** `text(value)`, `image(value)` (magic-byte verified and deduplicated to temp files via `ImageTempWriter`), `console.log`/`info`/`warn`/`error`/`debug` and `print(...)`, script `return` values, and `exit()` for clean early termination.
- **Branch-scoped `store(key, value)` and `load(key)` (`store.blood`, `extensions/codemode/store.blood`).** Staged in memory during a run with limits of `262,144` chars per value (`MAX_STORE_VALUE_CHARS`) and `1,048,576` chars total (`MAX_STORE_TOTAL_CHARS`). Passing `nil` deletes a key. Writes commit to the session tree as a `custom` entry (`customType: "codemode-store"`) only when the script succeeds, and replay strictly along the active branch.
- **Discovery helpers (`discovery.blood`).** `api(...)`, `ALL_TOOLS`, `searchTools(query, opts)`, `describeTool(name)`, and `describeNamespace(name)` inspect available and connecting namespaces and return compact TypeScript-style declarations.
- **Model calls (`models_bridge.blood`, `extensions/codemode/models.blood`).** `models.getModelsOfType(type, provider)`, `models.getAvailableOfType(type, provider)`, `models.getModelOfType(type, provider, id)`, `models.classify(model, context)`, and `models.generateImages(model, context, options)` call configured image and classifier models through `CatalogModelBridge` using `std.Redacted` credentials. `ModelRunner` caps concurrency at `4` in-flight calls (`MAX_CONCURRENT_MODEL_CALLS`) and rolls token usage and cost into `ToolResult.usage` and session `Usage` entries.
- **Concurrency helpers.** `parallel(calls)` and `all_settled(calls)` execute lists of call descriptors or Lua functions.

### Persistent fabric actions, mesh, actors, memory, and tasks

The built-in `bloodmode` tool also supports direct `action` dispatch (`exec`, `mesh_get`, `mesh_put`, `mesh_delete`, `decision_raise`, `decision_answer`, `decision_get`, `decision_cancel`, `recall`, `declarations`, `actors`, `actor_send`, `actor_recv`, `actor_steer`, `actor_stop`, `actor_list`, `memory_put`, `memory_get`, `memory_search`, `memory_delete`, `task_status`, `task_tail`, `task_stop`, `task_wait`) and `steps` pipelines, storing state under `<cwd>/.bloodypi/runtime`:

- **Policy and circuit breaker (`policy.blood`).** `ToolPolicy` blocks model-only tools and self-recursion. `RepeatGuard` warns at 3 identical runs and blocks at 6.
- **CAS mesh and decisions (`mesh_cas.blood`).** Persists compare-and-swap KV entries and coordinator decisions to `.bloodypi/runtime/mesh.json` with tombstone bounding and dead-PID stale-lock reaping.
- **SQLite index (`index_db.blood`).** `IndexDb` stores conversation, actor, actor mailbox (`actor_messages`), memory note (`memory_notes`), and decision metadata in `.bloodypi/runtime/index.sqlite` in WAL mode.
- **Persistent actors and mailboxes (`actors.blood`).** `ActorRegistry` and `ActorBudgetLedger` provide registration, epoch tracking, `send_message`, `recv_messages`, `steer_actor`, `stop_actor`, `mark_completed`, `actor_logs`, and `valid_while`.
- **Persistent memory (`memory.blood`).** `MemoryStore` supports `memory_put`, `memory_get`, `memory_search` (BM25 lexical search via `recall_lex`), `memory_delete`, tag and TTL filtering, and `memory_compact` (via `entropy_form`).
- **Guest Lua repair (`repair.blood`).** `repair_guest_lua` and `diagnose_lua_error` normalize common guest Lua syntax issues and attach type and runtime guidance on failure.
- **Detached background tasks (`tasks.blood`).** Passing `background: true` launches detached execution via `TaskRunner`, bridging `pi_jobs` and `pi_durable` WAL checkpoints under `<state_dir>/tasks` and `<state_dir>/wal`.
- **CLI and stress verification.** Run `bloodypi bloodmode <eval|mesh|declarations|memory|actors|tasks>` from the terminal. Stress-test multi-process CAS contention, dead-PID lock reaping, WAL concurrency, and detached tasks with `python3 ./.agents/skills/verify-bloodypi/scripts/verify-fabric-stress.py --bin ./bloodypi`.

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
