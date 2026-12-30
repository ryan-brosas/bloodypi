# pi_coding_agent

CLI binary (`pi_coding_agent.main`), cwd-bound services (`AgentServices`), unified `SessionRuntime`, 12 built-in coding tools, JSONL v3 sessions, compaction, HTML export, 35-command NDJSON RPC, and Linux/Omarchy integration.

## Package layout

| Path | Contents |
| --- | --- |
| `package.blood`, `README.md` | Package manifest and this guide |
| `src/` | Blood sources (see below) |
| `schemas/` | Generated JSON Schemas for `settings.json`, `keybindings.json`, `mcp.json`, `models.json`, and themes |
| `fixtures/` | Shared test fixtures (`assistant-message-with-thinking-code.json`, `before-compaction.jsonl`, `large-session.jsonl`, `skills/`, `skills-collision/`) |
| `scripts/` | `generate-schemas.sh` (`--check` for drift), `generate-references.sh` (`--check` for drift), `migrate-sessions.sh`, `parity-ledger.json`, `check-parity-ledger.py`, `verify-external-oracles.py`, `run-mcp-conformance.py`, `mcp-conformance-baseline.json`, and `verify-sanitizers.sh` |
| `examples/` | Workspace member `pi_coding_agent_examples` (`package.blood`, `run-all.sh`, 14 offline SDK examples `src/sdk_01_minimal.blood` through `src/sdk_14_bloodmode_mcp.blood` including `src/sdk_06_extensions.blood` and `src/sdk_09_api_keys_and_oauth.blood`, `src/rpc_client.blood`, `bloodmode/{01_repo_audit,02_batch_transform,03_branch_checkpoint}.lua`, and 4 legacy samples), indexed in `examples/README.md` |

The schemas are built from `src/core/schemas/` with `pi_schema` (`$ref`, `$defs`, `patternProperties`, and `add_definitions`) and shared model definitions from `packages/ai/src/model_schema.blood` (`pi_ai.model_schema`), then written by `bloodypi schemas generate`. Run `bloodypi schemas validate <name> <file>` to validate a config file and `bloodypi schemas references` to regenerate or check [docs/models-configuration.md](../../docs/models-configuration.md). Tests in `src/core/schemas/schemas_tests.blood` fail when the committed schemas or reference doc drift.

## Purpose and layer

`pi_coding_agent` sits in the application layer of the workspace (`workspace.blood` and root `package.blood`, which sets `entry: "pi_coding_agent.main"` so `packages/coding-agent/examples` can depend on `pi_coding_agent`). It integrates `pi_schema`, `pi_telemetry`, `pi_env`, `pi_ai`, `pi_mcp`, `pi_agent`, `pi_bloodmode`, `pi_jobs`, `pi_repomap`, `pi_review`, and `pi_tui` into the `bloodypi` executable.

## Dependencies and capability grants

`packages/coding-agent/package.blood` sets `entry: "pi_coding_agent.main"`, enables `ffi: Ffi {}`, and declares 20 dependencies:

- Workspace packages (11): `pi_schema`, `pi_telemetry`, `pi_env` (`caps: [.Env, .Fs]`, `allow_ffi: true`), `pi_ai` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`), `pi_mcp` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`), `pi_agent` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`), `pi_bloodmode` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`), `pi_jobs` (`caps: [.Clock, .Env, .Fs, .Process]`), `pi_repomap` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`), `pi_review` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`), and `pi_tui` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio, .Tty]`, `allow_ffi: true`).
- Stdlib packages (9): `fuzzy`, `yaml`, `regex`, `walk` (`caps: [.Env, .Fs]`, `allow_ffi: true`), `diff` (`allow_ffi: true`, `allow_callbacks: [...]`), `html`, `http` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`), `image`, and `terminal` (`caps: [.Env]`, `allow_ffi: true`).
- Test-only dependencies (`test_deps`): `verify`, used by `src/tests/model_verify_tests.blood` for `verify.Model`, `verify.Sut`, and `verify.property`.

## Algebraic services and capability boundaries

`pi_coding_agent` isolates stateful and I/O-bearing collaborators behind Blood `shareable service` and `layer` boundaries so production and test code share the same control paths:

| Service | Layer implementations | Ownership |
| --- | --- | --- |
| `CredentialService` (`runtime/auth_service.blood`) | `FileCredentialService`, `MemoryCredentialService` | `std.Redacted<str>` credential resolution from flags, env, and `auth.json` |
| `FileMutationQueue` (`tools/mutation_queue.blood`) | `InProcessMutationQueue` | Deadlock-free FIFO serialization per canonical file path across `edit` and `write` |
| `ToolCatalog` (`tools/catalog.blood`) | `InProcessToolCatalog`, `SharedToolCatalog` | Exposure filtering (`Direct`, `Deferred`, `Codemode`, `ModelOnly`, `Hidden`), namespaces, and deferred activation |
| `ModelBridge` (`pi_bloodmode.models_bridge`) | `CatalogModelBridge`, `ReadOnlyCatalogModelBridge` (`core/tools/bloodmode/models.blood`) | Script `models.*` queries, `classify`, and `generateImages` with `std.Redacted` auth |
| `WorkerGate` (`pi_bloodmode.workers`) | `LiveWorkerGate` | Process-wide FIFO codemode worker concurrency gate (`PI_CODEMODE_MAX_WORKERS`) |
| `McpBridge` (`core/tools/bloodmode/exec.blood`) | `RuntimeMcpBridge` (`core/runtime/tool_host.blood`), `NamespaceRegistryMcpBridge` and `NullMcpBridge` (`core/tools/bloodmode/exec.blood`) | Live MCP tool execution, connecting-namespace waits, and MCP tool/namespace discovery |
| `CodemodeHostBridge` (`pi_bloodmode.sandbox`) | `CodingAgentCodemodeBridge` (`core/tools/bloodmode/exec.blood`) | Built-in and MCP tool execution (delegating MCP calls to `McpBridge`) from inside Lua 5.1 codemode scripts |
| `ToolHost` (`pi_agent.loop`) | `AgentToolHost` (`core/runtime/tool_host.blood`), `RegistryToolHost` (`core/tools/registry.blood`) | Dynamic per-turn `specs()` refresh and tool execution for `pi_agent` |

## Concept-first module layout

### Source root

`src/` holds only the package marker, the binary entry point, and five concept directories.

| Path | Concept |
| --- | --- |
| `src/lib.blood`, `src/main.blood` | Package marker (`ready`, `version`) and binary entry point (`main`) |
| `src/cli/` | Flag parser and typed subcommand router |
| `src/core/` | Agent domain: settings, trust, sessions, models, resources, compaction, MCP, runtime, tools |
| `src/modes/` | Execution modes: print, RPC, interactive |
| `src/utils/` | Linux and Omarchy platform helpers |
| `src/tests/` | Cross-cutting integration and parity tests |

### `src/cli/`

| Module | Concept and key exports |
| --- | --- |
| `args.blood` | Flag parser and validator (`CliMode`, `Subcommand`, `ArgError`, `CliArgs`, `parse_args`, `help_text`, `version_text`) |
| `schemas.blood` | `bloodypi schemas list\|print\|generate\|check\|validate\|references` over the config schemas and `docs/models-configuration.md` |
| `file_processor.blood` | `@file` attachments: text wrapped in `<file name=...>`, images resized into image blocks (`process_file_args`) |
| `lib.blood` | Typed subcommand router (`CliCommand`, `dispatch_cli_args`) |
| `auth.blood`, `bloodmode.blood`, `config.blood` (`config`, `trust`, `doctor`), `io.blood`, `jobs.blood`, `map.blood`, `mcp.blood`, `models.blood`, `packages.blood`, `review.blood` | One subcommand family per file |

### `src/core/`

| Module | Concept and key exports |
| --- | --- |
| `schemas/` | One `pi_schema` definition per config file (`keybindings.blood`, `mcp.blood`, `models.blood`, `settings.blood`, `theme.blood`), shared helpers (`fields.blood`), shared model schemas from `packages/ai/src/model_schema.blood`, schema registry and validation (`lib.blood`, `ConfigSchemaKind`, `render_schema_document`, `check_schemas_dir`, `validate_config_json`), `docs/models-configuration.md` generator (`references.blood`), and tests (`schemas_tests.blood`) |
| `config_value.blood` | `!command`, `$VAR`, and literal config values resolved into `std.Redacted` (`CommandResolutionPolicy`; commands never run for untrusted projects) |
| `event_bus.blood`, `timings.blood`, `client_identity.blood` | In-process pull-based pub/sub (`EventBus`, `Subscription`), `PI_TIMING=1` startup phase marks (`Timings`, `TimingEntry`), and outbound `User-Agent` and provider attribution headers (`ClientIdentity`, `UserAgentMode`, `ClientAttribution`, `default_request_headers`) |
| `settings/` (`lib`, `defaults`, `diagnostics`, `parser`, `persistence`, `settings_tests`), `trust.blood`, `keybindings.blood` | Typed settings (`SettingsManager`, `Settings`, `SettingUpdate`, `defaults.CodemodeMode`, `diagnostics.SettingsDiagnostic` with runtime `pi_schema` validation, `parser.strip_bom`, `persistence.save_setting_str`), canonical ancestor-walk trust (`ProjectTrustStore`), and multi-key `keybindings.json` with runtime schema diagnostics (`KeyAction`, `parse_keybindings_with_diagnostics`, `load_keybindings_with_diagnostics`) |
| `model_catalog.blood`, `model_defaults.blood`, `virtual_models.blood`, `auth_guidance.blood`, `secrets.blood` | Multi-type `ModelCatalogSnapshot` (plus `std.sys.Process`-gated `!cmd` evaluation for `auth.json`), flagship defaults (`pick_default_model`), ordered virtual model fallback (`route_virtual_model`), structured `auth_guidance`, and `std.Redacted` secret helpers |
| `session/` (`lib`, `codec`, `tree`, `discovery`, `session_tests`), `session_ops.blood`, `usage_totals.blood`, `export_html/` (`lib`, `entries`, `tool_render`, `ansi`, `assets`, `export_html_tests`) | JSONL v3 `SessionManager` (UUIDv4 filenames, `Usage`, `ContextEdit`, `codemode-store`, recursive symlink-aware `list_sessions`), clone/import/gist/bug ops, usage totals with cache hit rate, and live HTML export with UTF-8-safe previews, ANSI, and diff rendering (`render_session_manager_html`) |
| `resources/` (`lib`, `frontmatter`, `skills`, `prompt_templates`, `system_prompt`, `resources_tests`), `package_manager.blood`, `doctor.blood`, `crash_log.blood`, `output_guard.blood` | Trust-gated resource loader (`LoadedResources`, `load_resources`), YAML frontmatter (`parse_frontmatter`, `split_frontmatter`), Agent Skills validation and `project > user > package` collision precedence (`load_skills_from_dir_with_diagnostics`, `validate_skill_name`), prompt templates (`expand_prompt_template`, `substitute_template_args`), `AGENTS.md` context discovery and `<codemode>` system prompt assembly (`build_system_prompt_with_codemode`), package manager, diagnostics, crash logging, and output sanitization |
| `runtime/` | Lifecycle split between cwd-bound `AgentServices` (`services.blood`, `McpRuntimeHandle`), single-source-of-truth `SessionRuntime` (`session_runtime.blood`, wiring `EventBus`, `Timings`, `Config.headers` from `client_identity`, and live mid-turn `LiveQueues` with `DeliveryMode`), turn execution (`turn_execution.blood`), virtual model routing (`virtual_routing.blood`), prompt assembly (`prompt_assembly.blood`), `CredentialService` (`auth_service.blood`), `AgentToolHost` (`tool_host.blood`), and facade (`lib.blood`) |
| `compaction/` | Compaction engine (`engine.blood`: `should_compact`, `find_cut_point`, `compact_session`), file-ops tracking (`file_ops.blood`), 2,000-char tool serialization and prompt builder (`summary.blood`), abandoned-branch summarization (`branch_summary.blood`), and facade (`lib.blood`) |
| `mcp/` | Trust-gated config with runtime schema validation and `std.Redacted` interpolation (`config.blood`), exposure modes (`exposure.blood`), connecting-namespace state machine (`namespaces.blood`, `NamespaceRegistry`), MCP resource tools (`resources.blood`), server connection lifecycle (`connection.blood`), tool and resource dispatch (`dispatch.blood`), persistent `McpRuntime` (`runtime.blood`), and facade (`lib.blood`) |
| `tools/` | 12 built-in tools (`read.blood`, `bash.blood`, `edit.blood`, `edit_diff.blood`, `write.blood`, `grep.blood`, `find.blood`, `ls.blood`, `tool_search.blood`, `jobs.blood`, `map.blood`, `review.blood`; `write.blood` and `edit.blood` resolve file symlinks before write) and shared tool core (`registry.blood`, `catalog.blood`, `context.blood`, `result.blood`, `mutation_queue.blood`, `output_accumulator.blood`, `image_process.blood`, `truncate.blood`, `path_utils.blood`) |
| `tools/bloodmode/` | Router and schema (`lib.blood`) plus `exec`, `models`, `store`, `output`, `mesh`, `memory`, `actors`, `tasks` |

### `src/modes/` and `src/utils/`

| Path | Concept and key exports |
| --- | --- |
| `modes/print_mode.blood` | `-p` and `--mode json` runners |
| `modes/rpc/` | Strict LF-only framing (`framing.blood`, `LfLineReader`), typed 35-command protocol (`protocol.blood`, `RpcCommand`, `parse_rpc_command`), execution (`handler.blood`), live-streaming stdin/stdout loop with immediate abort routing and mid-turn `LiveQueues` steering/follow-up using `DeliveryMode` (`loop.blood`, `live.blood`), subprocess client (`client.blood`, `RpcClient`, `RpcClientOptions`, `RpcClientError`, `parse_rpc_response`), and facade (`lib.blood`) |
| `modes/interactive/` | TUI bootstrapper (`runner.blood`), background actor loop (`actor.blood`, `UiSyncSlot`), slash-command handlers (`commands.blood`), `SessionRuntime` to `TuiState` projections (`projections.blood`), trust-gated theme loader (`themes.blood`), and facade (`lib.blood`) |
| `utils/linux.blood` | Linux and Omarchy helpers (`resolve_cwd`, clipboard, editor, `colors.toml`) |

Unit tests sit beside the module they cover (`*_tests.blood`), with 7 inline tests inside `cli/args.blood`, `core/crash_log.blood`, `core/model_defaults.blood`, and `core/secrets.blood`. Cross-cutting suites, the `FauxServer` test helper (`harness.blood`), behavioral suites (`suite_*_tests.blood`), regressions (`regressions_*_tests.blood`), `std.Tape` property and fuzz tests (`property_fuzz_tests.blood`), and `verify` formal stateful conformance and shrinking property tests (`model_verify_tests.blood`) live in `src/tests/`. See [docs/testing.md](../../docs/testing.md) for the full test file map (333/333 passing in debug and `--release`, 5/5 passing under `--fuzz 100`).

## Check, test, and build

Layout rules and the relocation runbook live in the [coding-agent-layout](../../.agents/skills/coding-agent-layout/SKILL.md) skill.

```bash
python3 ./.agents/skills/coding-agent-layout/scripts/check-layout.py
python3 ./.agents/skills/coding-agent-layout/scripts/check-layout.py --full --bin ./bloodypi
./packages/coding-agent/scripts/verify-sanitizers.sh
python3 ./packages/coding-agent/scripts/run-mcp-conformance.py --bin ./bloodypi
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check packages/coding-agent/src/main.blood
blood --db "$DB_DIR" lint packages/coding-agent
blood --db "$DB_DIR" test packages/coding-agent
blood --db "$DB_DIR" build pi_coding_agent.main --release -o ./bloodypi
```
