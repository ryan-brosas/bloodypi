# Changelog

All notable changes to BloodyPi are documented in this file.

## [Unreleased]

### Added
- **Background jobs runtime (`pi_jobs`, `pi_coding_agent`)**: Added `packages/jobs` (`pi_jobs`) with native OS process spawning (`runner`, `session`), 1 MiB ring spooling (`spool`), `<state_dir>/jobs/` persistence (`store`), `JobState` machine (`jobs`), `SIGTERM` -> `SIGKILL` watchdog (`watchdog`, `monitor`), decision/wire codecs (`decision`, `wire`), JSON/human reports (`report`), and batch supervision (`serve`). Wired into `pi_coding_agent` as the built-in `jobs` tool and `bloodypi jobs <start|list|status|tail|wait|stop|close|serve>` CLI subcommand, with `check_jobs` added to `verify-tools-e2e.py`.
- **Bloodmode runtime (`pi_bloodmode`, `pi_coding_agent`)**: Replaced `packages/codemode` (`pi_codemode`) with `packages/bloodmode` (`pi_bloodmode`), adding `mesh_cas` (CAS KV and decisions in `mesh.json`), `index_db` (SQLite `IndexDb`), `budget` (`SandboxLimits`, `BudgetTracker`, `bound_model_output`), `policy` (`ToolPolicy` self-recursion and model-only blocking, `RepeatGuard`), `recall_lex` (BM25 + fuzzy `rank_tools`), `entropy_form` (`entropy_normalize_form`, `entropy_compact`), `audit` (`AuditLog`, `ResultCache`, sidecar capture), `actors` (`ActorRegistry`, `ActorBudgetLedger`), `exec_limits`, and `shell_subset`. Wired into `pi_coding_agent` as the built-in `bloodmode` tool and `bloodypi bloodmode <eval|mesh|declarations|actors>` CLI subcommand, with `check_bloodmode` added to `verify-tools-e2e.py`.
- **Model store and auth-only listing (`pi_ai`, `pi_coding_agent`)**: Added provider-keyed `models-store.json` loading and remote refresh, auth-only `--list-models` filtering, and `pi_coding_agent.model_defaults` (`default_model_per_provider`, `default_model_for_provider`, `pick_default_model`) for flagship model selection.
- **OpenAI Codex parity (`pi_ai`, `pi_coding_agent`)**: Added `openai-codex` OAuth PKCE login, JWT account extraction, and ChatGPT backend Responses API parity, isolated from `OPENAI_API_KEY`.
- **Full TUI rendering and editor parity (`pi_tui`)**:
  - `oklab.blood`: OkHSL to sRGB conversion and `okhsl(...)` theme token parsing.
  - `logo.blood`: 5x2 half-block BloodyPi crimson/ember logo, wordmark, braille spinner frames, and 2-line footer hints.
  - `latex.blood`, `mermaid.blood`, `diff.blood`, `markdown.blood`, `terminal_image.blood`: LaTeX math-to-Unicode conversion, Mermaid flowchart and sequence diagram rendering, inline word-level diff highlighting, full Markdown blocks, and Kitty/iTerm2 terminal image rendering with ASCII fallback.
  - `kill_ring.blood`, `undo_stack.blood`, `word_nav.blood`: Emacs kill ring (`Ctrl+K`, `Ctrl+Y`, `Alt+Y`), bounded coalesced undo/redo (`Ctrl+_`), and word boundary navigation.
  - `easter_eggs.blood`: `/armin`, `/3d`, and `/radius` interactive animations.
  - Interactive scrollbar click/drag, collapsed-card scrolling, user-echo deduplication, and all interactive overlays (`ModelPicker`, `SessionPicker`, `TreeNav`, `LoginPicker`, `LogoutPicker`, `SettingsMenu`, `ThemePicker`, `ThinkingPicker`, `ForkPicker`, `ScopedModelsPicker`, `TrustPicker`, `Help`, `SlashAutocomplete`, `FileAutocomplete`).
- **Full TUI slash commands (`pi_tui`)**: Added `/settings`, `/model`, `/tree`, `/thinking`, `/scoped-models`, `/export`, `/import`, `/share`, `/bug`, `/copy`, `/name`, `/session`, `/changelog`, `/hotkeys`, `/fork`, `/clone`, `/trust`, `/login`, `/logout`, `/new`, `/compact`, `/resume`, `/reload`, `/quit`, `/exit`, `/theme`, `/help`, and `/clear`.
- **Rich HTML export and expanded RPC (`pi_coding_agent`)**: Added dark/light themed self-contained HTML export (`export_html.blood`) and expanded `--mode rpc` NDJSON command and event handling (`rpc_mode.blood`, including `abort_bash`, `clear_queue`, `clone`, `get_available_thinking_levels`, `get_entries`, and `get_tree`).
- **All 10 OAuth providers (`pi_ai`, `pi_coding_agent`)**: Added `google-ai-ultra`, `openai-chatgpt`, `xai`, `kimi-coding`, `meta`, and `radius` alongside `github-copilot`, `openai-codex`, `anthropic`, and `openrouter` in `pi_ai.oauth` (`all_oauth_providers`), plus `auth login <provider>` and `auth logout <provider>` in `pi_coding_agent.subcommands`.
- **AWS Bedrock Converse + SigV4 (`pi_ai`)**: Added `pi_ai.bedrock` with AWS SigV4 SHA-256 HMAC request signing, Converse streaming request builder and decoder, and `ApiKind.BedrockConverseStream` dispatch in `pi_ai.client`.
- **Image and classifier APIs (`pi_ai`)**: Added `openrouter-chat-images` to `pi_ai.images`, and `cloudflare-workers-ai-system-one` and `typesafe-system-one` classifiers to `pi_ai.classifiers`.
- **Coding-agent parity modules (`pi_coding_agent`)**: Added `virtual_models` (`VirtualModel`, `load_virtual_models`, `resolve_virtual_model`), `usage_totals` (`SessionUsageTotals`, `compute_session_stats`, `format_session_stats`), `session_ops` (`clone_session`, `import_session`, `export_session_auto`, `share_session_gist`, `collect_bug_report`), and `trust` (`save_project_trust`).
- **Verification skill and harnesses (`.agents/skills/verify-bloodypi/`)**: Added `verify-gates.sh` for check/lint/debug/release/build gates and `verify-pty.py` for stdlib-based (`TerminalEmulator`) PTY verification of startup, editor shortcuts, scrolling, overlays, easter eggs, CLI, and RPC.

## [0.1.0]

### Added
- **12-package Blood `0.0.26` workspace**: Implemented `pi_schema`, `pi_telemetry`, `pi_env`, `pi_ai`, `pi_mcp`, `pi_agent`, `pi_tui`, `pi_codemode`, `pi_durable`, `pi_chord`, `pi_coding_agent`, and `pi_evals` compiling to a single native ELF binary (`./bloodypi`).
- **LLM wire protocols & catalog**: OpenAI Completions, OpenAI Responses, Anthropic Messages, Google Gemini, `pi-messages`, `google-interactions`, `mistral-conversations`, image/classifier APIs, OAuth PKCE/device-code/token refresh, and the full upstream model catalog (`catalog_generated.blood`).
- **Coding agent & modes**: Interactive TUI, `-p` print mode, `--mode json` event streaming, `--mode rpc` loop, JSONL v3 sessions, HTML export, built-in tools (`read`, `bash`, `edit`, `write`, `grep`, `find`, `ls`), and sandboxed Lua 5.1 `execute_lua` codemode.
- **Linux / Omarchy integration**: `./scripts/install-linux.sh`, `--doctor`, `/proc/self/cwd` resolution, Wayland/OSC 52 clipboard, `$EDITOR`/`omarchy-launch-editor`, Omarchy `colors.toml` theme sync, and `install`/`remove`/`list`/`update` package management.
