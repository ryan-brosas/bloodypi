# Vertical Slices and Carry-Over Ledger

BloodyPi is built in thin end-to-end vertical slices across the 12-package workspace rather than speculative bottom-up abstractions. Every slice lands compiling code, tests, and updated docs together.

## Package Slice Map

| Package | Blood Module | Slice Status | What Exists |
|---|---|---|---|
| `packages/schema` | `pi_schema` | Slice 0 (Scaffold) | `package.blood`, `src/lib.blood`, smoke test; JSON Schema compiler pending |
| `packages/telemetry` | `pi_telemetry` | Slice 0 (Scaffold) | `package.blood`, `src/lib.blood`, smoke test; spans/metrics contracts pending |
| `packages/env` | `pi_env` | Slice 0 (Scaffold) | `package.blood`, `src/lib.blood`, smoke test; SSH/remote `ExecutionEnv` pending |
| `packages/ai` | `pi_ai` | Slice 1–3 (Implemented) | Core types, model catalog (`models.json`), auth (`std.Redacted`), OpenAI Completions, OpenAI Responses, Anthropic Messages, Google Gemini, SSE decoders, thinking budgets, cost calculation |
| `packages/mcp` | `pi_mcp` | Slice 3 (Implemented) | Standalone MCP client extracted from agent loop with clean shutdown |
| `packages/agent` | `pi_agent` | Slice 2–3 (Implemented) | `AgentEvent` stream, tool-calling agent loop |
| `packages/tui` | `pi_tui` | Slice 3–4 (Implemented) | `TuiState`, differential terminal renderer, `UiPalette`/themes, input, overlays, async actor loop (`run_interactive`), deadlock-safe exit |
| `packages/codemode` | `pi_codemode` | Slice 0 (Scaffold) | `package.blood`, `src/lib.blood`, smoke test; sandboxed tool-only execution pending |
| `packages/durable` | `pi_durable` | Slice 0 (Scaffold) | `package.blood`, `src/lib.blood`, smoke test; durable conversation/task runtime pending |
| `packages/chord` | `pi_chord` | Slice 0 (Scaffold) | `package.blood`, `src/lib.blood`, smoke test; cross-process object runtime pending |
| `packages/coding-agent` | `pi_coding_agent` | Slice 1–4 (Implemented) | CLI (`args`), `-p` text mode, `--mode json` streaming, `--mode rpc` loop, `SessionManager` (JSONL v3, `--continue`, `--fork`), HTML export, settings, prompt templates, compaction, built-in tools (`read`, `bash`, `edit`, `write`, `grep`, `find`, `ls`) |
| `packages/evals` | `pi_evals` | Slice 0 (Scaffold) | `package.blood`, `src/lib.blood`, smoke test; evaluation suite pending |

## Carry-Over

Items deferred from completed slices, tracked here so nothing disappears silently:

### Platform & Apps
- **`apps/roam` (Pi Roam):** Server/worker/web plugin host and UI from `upstream-pi/apps/roam` is not yet ported. Blocked on `pi_chord` and `pi_durable`.
- **TypeScript `jiti` extensions and npm/git Pi packages:** Upstream Pi loads runtime TS extensions via `jiti`. BloodyPi is ahead-of-time compiled in Blood; a native plugin/extension ABI or WASM/codemode story is not yet designed.

### Providers & Auth
- **AWS Bedrock and Google Vertex SigV4 / ADC auth:** `pi_ai` currently supports OpenAI Completions, OpenAI Responses, Anthropic Messages, and Google Gemini API-key/bearer auth. SigV4 request signing and GCP ADC token exchange are carried over.
- **OAuth `/login` interactive flows:** Interactive browser/device OAuth login flows in `pi_ai.auth` are carried over; env vars and `models.json` are active.

### Scaffolded Packages (Slice 0 -> Slice 5+)
- **`packages/schema`:** Compile JSON Schema drafts 2020-12 and 7 into Blood validators.
- **`packages/telemetry`:** Port `pi-telemetry` contract schemas and in-memory test adapter.
- **`packages/env`:** Port `ExecutionEnv` trait and SSH/local daemon transport.
- **`packages/codemode`:** Sandboxed script/tool execution boundary.
- **`packages/durable`:** Durable conversation, task, and document runtime.
- **`packages/chord`:** Cross-process contracts, stores, admission, and links.
- **`packages/evals`:** Offline and opt-in live-provider agent benchmarks.

### Known CLI / TUI Polish
- **`resolve_cwd()` vs `$PWD`:** Verify `resolve_cwd()` uses `getcwd()` rather than `$PWD` when spawned from a parent that `chdir`s without updating `PWD`.
- **`--session <new_path>`:** Verify `--session <new_path>` creates the session file at `<new_path>` when the file does not yet exist rather than falling back to `--session-dir`.
- **Decouple `pi_tui` from `pi_coding_agent` types:** Keep `ThemeTokens`, `TreeNodeItem`, and `SessionInfoSummary` self-contained in `pi_tui.state` so `pi_tui` depends only on `pi_ai` and `pi_agent`.
