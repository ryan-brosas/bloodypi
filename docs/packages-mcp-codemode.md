# Packages, skills, MCP, bloodmode, and security

`bloodypi` supports git-backed packages, Markdown skills and prompt templates, stdio and HTTP MCP servers, a sandboxed Lua 5.1 bloodmode runtime, and project-level trust gating.

## Package manager

Manage packages via CLI subcommands or directly in `settings.json` under `"packages"`:

- `bloodypi install <source> [-l|--local]`: Add `<source>` to `~/.bloodypi/agent/settings.json` (or `<cwd>/.bloodypi/settings.json` with `-l` / `--local`). If `<source>` is a git URL (`git:`, `https://`, `http://`, `ssh://`, or `git@`), `bloodypi` shallow-clones it (`git clone --depth 1`) into `~/.bloodypi/agent/git/<slug>`.
- `bloodypi remove <source> [-l|--local]` (or `bloodypi uninstall`): Remove `<source>` from global or local `settings.json`.
- `bloodypi list`: List all global and local packages.
- `bloodypi update [source...]`: Run `git pull --ff-only` in each cloned git package directory.

## Skills and prompt templates

### Skills

Skills are Markdown files with YAML frontmatter containing a required `description` (and optional `name` and `disable-model-invocation` boolean):

```markdown
---
name: my-skill
description: When to load this skill.
---
Instructions for the agent.
```

`bloodypi` discovers skills from `<dir>/<name>/SKILL.md` and `<dir>/*.md` (and paths passed via `--skill`). Visible skills are listed in `<available_skills>` in the system prompt so the agent can read them with the `read` tool when needed. Disable discovery with `--no-skills` (`-ns`).

### Prompt templates

Prompt templates are `.md` files with optional YAML frontmatter (`description`) stored in:

- Global: `~/.bloodypi/agent/prompts/*.md`
- Project: `<cwd>/.bloodypi/prompts/*.md`
- Extra paths: `--prompt-template <path>`

Project templates override global templates with the same filename stem. Invoke a template by typing `/<template-name> [args...]` in the editor or print mode. Template bodies support positional argument substitution (`$1`, `$2`, `$@`, `$ARGUMENTS`). Disable discovery with `--no-prompt-templates` (`-np`).

## Context files (`AGENTS.md` and `CLAUDE.md`)

By default, `bloodypi` loads `~/.bloodypi/agent/AGENTS.md` and walks from the filesystem root down to `<cwd>`, loading `AGENTS.md` (or `CLAUDE.md` if `AGENTS.md` is absent) in each directory. Disable this with `--no-context-files` (`-nc`).

## MCP servers (`mcp.json`)

Configure Model Context Protocol servers in:

- Global: `~/.bloodypi/agent/mcp.json`
- Project: `<cwd>/.bloodypi/mcp.json` (requires project trust)

Servers are defined under `"mcpServers"` using either `stdio` (`command`, `args`, `env`, `cwd`) or HTTP (`url`, `headers`), with an optional `"enabled": true|false` flag:

```json
{
	"mcpServers": {
		"filesystem": {
			"command": "npx",
			"args": ["-y", "@modelcontextprotocol/server-filesystem", "."]
		},
		"remote-docs": {
			"url": "https://example.com/mcp",
			"headers": {
				"Authorization": "Bearer ${TOKEN}"
			}
		}
	}
}
```

Discovered tools are registered with qualified names in the form `mcp__<server>__<tool>`. Inspect configured servers with `bloodypi mcp list`, `bloodypi mcp status`, or `/mcp` in the TUI. Disable MCP with `--no-mcp`.

## Sandboxed Lua 5.1 bloodmode (`pi_bloodmode`)

`packages/bloodmode` provides `BloodmodeSandbox` and the built-in `bloodmode` tool to run agent-generated Lua 5.1 scripts and tool pipelines without Node.js or external runtimes.

- **Built-in `bloodmode` tool:** Accepts a Lua `script`, a `steps` pipeline, or a direct `action` (`exec`, `mesh_get`, `mesh_put`, `mesh_delete`, `decision_raise`, `decision_answer`, `decision_get`, `decision_cancel`, `recall`, `declarations`, `actors`, `actor_send`, `actor_recv`, `actor_steer`, `actor_stop`, `actor_list`, `memory_put`, `memory_get`, `memory_search`, `memory_delete`, `task_status`, `task_tail`, `task_stop`, `task_wait`). Pass `background: true` to launch a detached background execution bridged to `pi_jobs` and `pi_durable`. Default state is stored under `<cwd>/.bloodypi/runtime`.
- **Host bridge (`sandbox`):** Lua scripts invoke enabled tools via `call_tool(name, args_json)`, emit output via `print(...)`, and call `mesh_get`, `mesh_put`, `mesh_delete`, `decision_raise`, `decision_answer`, `decision_get`, `decision_cancel`, `recall_rank`, `entropy_compact`, `actor_spawn`, `actor_status`, `actor_send`, `actor_recv`, `actor_steer`, `actor_stop`, `actor_list`, `memory_put`, `memory_get`, `memory_search`, `memory_delete`, `task_status`, and `task_stop`.
- **Resource budgets (`budget`):** `SandboxLimits` and `BudgetTracker` enforce `max_steps` (default `64`), `max_output_items` (`64`), and `max_output_chars` (`32768`), with `bound_model_output` for deterministic truncation.
- **Policy and circuit breaker (`policy`):** `ToolPolicy` blocks model-only tools and self-recursion (`call_tool("bloodmode", ...)`). `RepeatGuard` warns at 3 identical runs and blocks at 6.
- **CAS mesh and decisions (`mesh_cas`):** Persists compare-and-swap key-value entries and coordinator decisions to `.bloodypi/runtime/mesh.json` with tombstone bounding and short-lock reaping (including dead-PID stale locks).
- **SQLite index (`index_db`):** `IndexDb` stores conversation, actor, actor mailbox (`actor_messages`), memory note (`memory_notes`), and decision metadata in `.bloodypi/runtime/index.sqlite` using WAL mode.
- **Persistent actors and mailboxes (`actors`):** `ActorRegistry` and `ActorBudgetLedger` provide persistent actor registration, epoch/completion tracking, `send_message`, `recv_messages`, `steer_actor`, `stop_actor`, `mark_completed`, `actor_logs`, and `valid_while`.
- **Persistent memory (`memory`):** `MemoryStore` provides `memory_put`, `memory_get`, `memory_search` (BM25 lexical search via `recall_lex`), `memory_delete`, tag/TTL filtering, and `memory_compact` (via `entropy_form`).
- **Guest Lua repair (`repair`):** `repair_guest_lua` and `diagnose_lua_error` automatically normalize common guest Lua syntax/quote issues and attach actionable type/runtime guidance on failure.
- **Detached background tasks (`tasks`):** `TaskRunner` bridges `pi_jobs` detached execution with `pi_durable` WAL checkpoints under `<state_dir>/tasks` and `<state_dir>/wal`, supporting `tasks_start`, `tasks_status`, `tasks_tail`, `tasks_stop`, and `tasks_wait`.
- **Recall and entropy:** `recall_lex` ranks tools with BM25 and fuzzy matching (`rank_tools`). `entropy_form` normalizes and compacts JSON payloads. `audit` provides `AuditLog`, `ResultCache`, and sidecar capture.
- **CLI (`bloodypi bloodmode`) and verification:** Run `bloodypi bloodmode eval`, `bloodypi bloodmode mesh`, `bloodypi bloodmode declarations`, `bloodypi bloodmode actors`, `bloodypi bloodmode memory`, or `bloodypi bloodmode tasks` from the terminal. Stress-test multi-process CAS contention, dead-PID lock reaping, WAL concurrency, and detached background tasks with `python3 ./.agents/skills/verify-bloodypi/scripts/verify-fabric-stress.py --bin ./bloodypi`.

## Project trust (`/trust` and `--approve`)

Project-local configuration in `<cwd>/.bloodypi/` (such as `.bloodypi/settings.json` and `.bloodypi/mcp.json`) is gated by trust decisions stored in `~/.bloodypi/agent/trust.json`:

- Pass `-a` / `--approve` on the CLI to trust the current project for that run.
- Pass `-na` / `--no-approve` to ignore project-local configuration.
- Run `/trust` in the TUI to open the `TrustPicker` overlay and persist your trust decision for `<cwd>` in `trust.json`.

## Containerization and security

- **Native binary with explicit capabilities:** `bloodypi` compiles to a single native binary (`bloodypi`) with no JS/TS runtime. Every Blood function declares explicit `needs { ... }` effect capabilities (such as `std.sys.Fs`, `std.sys.Process`, and `http.Client`).
- **Credential protection:** API keys and OAuth tokens are wrapped in `std.Redacted<str>` in memory so they cannot be printed or logged accidentally.
- **Terminal hazard sanitization:** TUI rendering checks untrusted text with `terminal.has_term_hazard` and strips dangerous escape sequences via `terminal.sanitize`.
- **Containerized runs:** When running `bloodypi` inside a container, mount only the target workspace, set `BLOODYPI_AGENT_DIR` (or mount `~/.bloodypi/agent` read-only if session persistence is disabled with `--no-session`), and pass provider keys via environment variables rather than baking `auth.json` into images.
