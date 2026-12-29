# Vertical Slices and Carry-Over Ledger

BloodyPi is built in thin end-to-end vertical slices across the 12-package workspace rather than speculative bottom-up abstractions. Every slice lands compiling code, tests, and updated docs together.

## Package Slice Map

| Package | Blood Module | Slice Status | What Exists |
|---|---|---|---|
| `packages/schema` | `pi_schema` | Slice 5 (Implemented) | `Schema`, `SchemaKind`, `Property`, `AdditionalProperties`, `ValidationError`, `ValidationResult`, builders (`str_schema`, `num_schema`, `int_schema`, `bool_schema`, `obj_schema`, `arr_schema`, `one_of`, `any_of`, `all_of`, `nullable`, `to_json_schema`), `validate`, `validate_json`, `explain_errors`; wired into `pi_coding_agent.tools.registry` |
| `packages/telemetry` | `pi_telemetry` | Slice 5 (Implemented) | `Telemetry`, `MemoryControl`, `MemoryTelemetry`, `NoopTelemetry`, `with_span`, `SpanOptions`, `SpanRecord`, `SpanStatus`, `AttributeValue`, `TelemetryCarrier`, `render_spans_text`, `render_spans_json`, `render_metrics_text`, `render_metrics_json`; wired into `AgentSession.prompt` and `RegistryToolHost` |
| `packages/env` | `pi_env` | Slice 5 (Implemented) | `LocalExecutionEnv`, `FileEntry`, `FileKind`, `list_files`, `FileMatch`, `search_files`, `pi_folders_on`, `env_paths_on`, XDG base dirs (`xdg_config_home`, `xdg_cache_home`, `xdg_data_home`, `xdg_state_home`), `run_command`, `ProcessOptions`; wired into `pi_coding_agent.main` for `@` file autocomplete |
| `packages/ai` | `pi_ai` | Slice 1–3 (Implemented) | Core types, full upstream model catalog (`catalog_generated.blood`, `models.json`), all 10 OAuth providers (`pi_ai.oauth`: `all_oauth_providers`, PKCE / device-code / loopback callback / token refresh, `pi_ai.auth`, `std.Redacted`), OpenAI Completions, OpenAI Responses, Anthropic Messages, Google Gemini, AWS Bedrock Converse + SigV4 (`pi_ai.bedrock`, `ApiKind.BedrockConverseStream`), `pi-messages` (`pi_ai.pi_messages`), `google-interactions` (`pi_ai.google_interactions`), `mistral-conversations` (`pi_ai.mistral`), image APIs (`pi_ai.images`: `openrouter-images`, `openrouter-chat-images`, `pi-image`, `generate_images`), classifier APIs (`pi_ai.classifiers`: `openai-decisions`, `pi-decision`, `llama-cpp-classify`, `cloudflare-workers-ai-system-one`, `typesafe-system-one`, `classify`), Azure/Codex/Vertex/Copilot routing, `transform_messages` (`transform_for_model`), SSE decoders, thinking budgets, cost calculation |
| `packages/mcp` | `pi_mcp` | Slice 3 (Implemented) | Standalone MCP client extracted from agent loop with clean shutdown |
| `packages/agent` | `pi_agent` | Slice 2–3 (Implemented) | `AgentEvent` stream, tool-calling agent loop |
| `packages/tui` | `pi_tui` | Slice 3–4 (Implemented) | `TuiState`, differential terminal renderer, `UiPalette`/themes (`ThemeTokens.from_omarchy_colors`), `KeyBindings`, full built-in slash commands (`/login`..`/quit` via `builtin_slash_commands`, `execute_slash_command`), `UiCommand`, input, overlays (`LoginPicker`, `SettingsMenu`, `Hotkeys`), async actor loop (`run_interactive`), deadlock-safe exit |
| `packages/codemode` | `pi_codemode` | Slice 5 (Implemented) | `CodemodeSandbox`, `SandboxLimits`, `SandboxCall`, `SandboxStep`, `SandboxOutput`, sandboxed Lua 5.1 execution (`execute_lua` with `max_steps`, `print` capture, and `call_tool` host callback), `render_declarations`, `render_tool_signature`, `schema_to_type`, `rank_tools`, `RankedTool`, `to_codemode_identifier`, `find_tool_named` |
| `packages/durable` | `pi_durable` | Slice 5 (Implemented) | `MemStorage`, `WalStorage`, `WalRecord`, `TaskRecord`, `TaskStatus`, `Signal`, `TimerSpec`, `RetryPolicy`, `DurableError` |
| `packages/chord` | `pi_chord` | Slice 5 (Implemented) | `ChordHost`, `HostState`, `JobQueue`, `JobRecord`, `JobStatus`, `Registry`, `RegistryEntry`, `DocumentAddress`, `DocumentHistory`, `DocumentRecord` |
| `packages/coding-agent` | `pi_coding_agent` | Slice 1–5 (Implemented) | CLI (`args`, `subcommands` including `auth login <provider>` / `auth logout <provider>`), `-p` text mode, `--mode json` streaming, `--mode rpc` loop, `SessionManager` (JSONL v3, `--continue`, `--fork`), `session_ops` (`clone_session`, `import_session`, `export_session_auto`, `share_session_gist`, `collect_bug_report`), `usage_totals` (`SessionUsageTotals`, `compute_session_stats`, `format_session_stats`), `virtual_models` (`VirtualModel`, `load_virtual_models`, `resolve_virtual_model`), `trust` (`save_project_trust`), HTML export, settings, prompt templates, compaction, `linux` (`/proc/self/cwd`, `wl-copy`/`wl-paste` + OSC 52, `$EDITOR`/`omarchy-launch-editor`, Omarchy `colors.toml` sync), `doctor` (`--doctor`), `keybindings` (`keybindings.json`), `output_guard`, `crash_log`, `package_manager` (`install`/`remove`/`list`/`update` for git/local packs), built-in tools (`read`, `bash`, `edit`, `write`, `grep`, `find`, `ls`) with `pi_schema` validation, `pi_telemetry` spans, and `pi_env` `@` file autocomplete |
| `packages/evals` | `pi_evals` | Slice 5 (Implemented) | `EvalPlan`, `EvalCase`, `EvalAssertion`, `EvalRunResult`, `EvalCaseResult`, `AssertionResult`, `run_eval_plan`, `format_markdown_report`, `format_json_report` |

## Carry-Over

Items deferred from completed slices, tracked here so nothing disappears silently:

### Platform & Apps
- **`apps/roam` (Pi Roam):** Server/worker/web plugin host and UI from `upstream-pi/apps/roam` is not yet ported.
- **TypeScript `jiti` extensions:** Upstream Pi loads runtime TS extensions via `jiti`. BloodyPi is ahead-of-time compiled in Blood; a native plugin/extension ABI is carried over (`pi_coding_agent.package_manager` handles git/local skill, prompt, and theme packs).
- **SSH / remote `ExecutionEnv` daemon:** `pi_env` currently implements local filesystem listing (`LocalExecutionEnv`, `list_files`, `search_files`) and process execution (`run_command`); SSH/remote daemon transport is carried over.

### Providers & Auth
- **GCP Vertex ADC auth:** `pi_ai` routes OpenAI, Anthropic, Google Gemini, AWS Bedrock Converse + SigV4 (`pi_ai.bedrock`), `pi-messages`, `google-interactions`, `mistral-conversations`, Azure, Codex, Vertex, and Copilot using API-key/bearer, SigV4, or OAuth PKCE/device-code auth across all 10 OAuth providers (`std.Redacted`). GCP ADC token exchange is carried over.
