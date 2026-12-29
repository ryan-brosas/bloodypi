# Changelog

All notable changes to BloodyPi are documented in this file.

## [Unreleased]

### Added
- **Full TUI slash commands and overlays (`pi_tui`)**: Added the full upstream built-in slash command set (`/settings`, `/model`, `/tree`, `/thinking`, `/scoped-models`, `/export`, `/import`, `/share`, `/bug`, `/copy`, `/name`, `/session`, `/changelog`, `/hotkeys`, `/fork`, `/clone`, `/trust`, `/login`, `/logout`, `/new`, `/compact`, `/resume`, `/reload`, `/quit`, `/exit`, `/theme`, `/help`, `/clear`) and interactive `LoginPicker`, `SettingsMenu`, and `Hotkeys` overlays.
- **All 10 OAuth providers (`pi_ai`, `pi_coding_agent`)**: Added `google-ai-ultra`, `openai-chatgpt`, `xai`, `kimi-coding`, `meta`, and `radius` alongside `github-copilot`, `openai-codex`, `anthropic`, and `openrouter` in `pi_ai.oauth` (`all_oauth_providers`), plus `auth login <provider>` and `auth logout <provider>` in `pi_coding_agent.subcommands`.
- **AWS Bedrock Converse + SigV4 (`pi_ai`)**: Added `pi_ai.bedrock` with AWS SigV4 SHA-256 HMAC request signing, Converse streaming request builder and decoder, and `ApiKind.BedrockConverseStream` dispatch in `pi_ai.client`.
- **Image and classifier APIs (`pi_ai`)**: Added `openrouter-chat-images` to `pi_ai.images`, and `cloudflare-workers-ai-system-one` and `typesafe-system-one` classifiers to `pi_ai.classifiers`.
- **Coding-agent parity modules (`pi_coding_agent`)**: Added `virtual_models` (`VirtualModel`, `load_virtual_models`, `resolve_virtual_model`), `usage_totals` (`SessionUsageTotals`, `compute_session_stats`, `format_session_stats`), `session_ops` (`clone_session`, `import_session`, `export_session_auto`, `share_session_gist`, `collect_bug_report`), and `trust` (`save_project_trust`).

## [0.1.0]

### Added
- **12-package Blood `0.0.26` workspace**: Implemented `pi_schema`, `pi_telemetry`, `pi_env`, `pi_ai`, `pi_mcp`, `pi_agent`, `pi_tui`, `pi_codemode`, `pi_durable`, `pi_chord`, `pi_coding_agent`, and `pi_evals` compiling to a single native ELF binary (`./bloodypi`).
- **LLM wire protocols & catalog**: OpenAI Completions, OpenAI Responses, Anthropic Messages, Google Gemini, `pi-messages`, `google-interactions`, `mistral-conversations`, image/classifier APIs, OAuth PKCE/device-code/token refresh, and the full upstream model catalog (`catalog_generated.blood`).
- **Coding agent & modes**: Interactive TUI, `-p` print mode, `--mode json` event streaming, `--mode rpc` loop, JSONL v3 sessions, HTML export, built-in tools (`read`, `bash`, `edit`, `write`, `grep`, `find`, `ls`), and sandboxed Lua 5.1 `execute_lua` codemode.
- **Linux / Omarchy integration**: `./scripts/install-linux.sh`, `--doctor`, `/proc/self/cwd` resolution, Wayland/OSC 52 clipboard, `$EDITOR`/`omarchy-launch-editor`, Omarchy `colors.toml` theme sync, and `install`/`remove`/`list`/`update` package management.
