# Sessions, export, JSON, and RPC

`bloodypi` persists conversations as append-only JSONL v3 trees, tracks file operations across compactions and branch summaries, exports live standalone HTML reports, and exposes JSON event streaming and a typed 35-command RPC protocol.

## JSONL v3 session format and storage

Sessions are stored under `~/.bloodypi/agent/sessions/<cwd-slug>/` (or `--session-dir`). The `<cwd-slug>` encodes the normalized working directory by replacing path separators with `-` wrapped in `--` (for example, `/home/user/proj` becomes `--home-user-proj--`).

New session files use RFC 4122 UUIDv4 IDs (`generate_session_id`) with filenames in the form `<sanitized-rfc3339-timestamp>_<uuidv4>.jsonl` (`session_filename`).

Line 1 of each `.jsonl` file is the session header:

```json
{"type":"session","version":3,"id":"550e8400-e29b-41d4-a716-446655440000","timestamp":"2026-01-01T00:00:00Z","cwd":"/path/to/repo"}
```

Subsequent lines are `SessionEntry` records (`packages/coding-agent/src/core/session/{lib,codec,tree,discovery}.blood`) linked by `id` and `parentId`. `list_sessions` in `discovery.blood` recurses into regular and symlinked subdirectories while breaking cycles via canonical directory paths. `set_session_name` sanitizes newline runs to spaces and publishes `{"type":"session_info_changed","name":...}` on `EventBus` (`packages/coding-agent/src/core/event_bus.blood`) when subscribed. Startup phase durations are recorded by `Timings` (`packages/coding-agent/src/core/timings.blood`) when `PI_TIMING=1`.

- `message`: User, assistant, tool result, or custom message (`v2` `hookMessage` roles migrate to `custom` on load).
- `thinking_level_change`: Records `thinkingLevel` changes.
- `model_change`: Records `provider` and `modelId` switches.
- `compaction`: Stores `summary`, `firstKeptEntryId`, `tokensBefore`, optional `details` JSON (`readFiles` and `modifiedFiles`), optional `usage`, and `fromHook`.
- `branch_summary`: Stores a summary created when switching branches (`fromId`, `summary`, optional `details` file-ops JSON, optional `usage`, and `fromHook`).
- `context_edit`: Records targeted replacement or redaction of a prior entry's content (`targetId`, optional `replacementContent`).
- `usage`: Records standalone model usage and cost outside assistant turns (`kind`, `provider`, `model`, `usage`, optional `note`), such as classifier or image calls from `bloodmode`.
- `custom`: Structured branch-scoped extension state (`customType`, `data`). Used by `bloodmode` (`customType: "codemode-store"`) for `store()`/`load()` key-value deltas and by virtual models (`customType: "pi.virtual-model-state"`) for sticky fallback state.
- `custom_message`: Structured custom message (`customType`, `content`, `display`, optional `details`).
- `label`: Attaches or clears a `label` on `targetId`.
- `session_info`: Updates the session display `name`.

## CLI session flags

- `-c`, `--continue`: Open the most recent session for the current working directory.
- `-r`, `--resume`: Open the `SessionPicker` overlay in the TUI to choose a session.
- `--session <path|id>`: Open a session by `.jsonl` file path or full or partial session ID.
- `--session-id <id>`: Open or create a session with the given ID.
- `--fork <path|id>`: Fork an existing session into the current working directory.
- `--session-dir <dir>`: Override the directory used for session lookup and storage.
- `--no-session`: Run ephemerally without writing a session file.
- `-n`, `--name <name>`: Set the session display name on startup.

## Tree navigation, branching, and labels

Every entry points to its `parentId`, forming a tree. Navigating to an earlier entry creates a new branch without overwriting existing history, and branch-scoped `codemode-store` entries replay only along the active path from root to `leaf_id`. Branch navigation preserves the live thinking level and writes a `thinking_level_change` entry on the next prompt when the live level differs from the branch record (ignoring model clamping such as `xhigh` to `high`). `packages/coding-agent/scripts/test/model_verify_tests.blood` checks `SessionManager` tree, branch, label, and compaction invariants with `verify.Model` and `verify.Sut` (`explore` and `conform`).

- `/tree` opens the `TreeNav` overlay to inspect the session tree, filter nodes (`Default`, `NoTools`, `UserOnly`, `LabeledOnly`, `All`), and branch to any entry.
- `/label <text>` attaches a label to the current session entry so it stands out in `/tree`.
- `/name <name>` sets or updates the session display name.
- `/fork` opens `ForkPicker` (or forks immediately) to branch from a previous user turn into a new session.
- `/clone` duplicates the current session to a new `.jsonl` file with `parentSession` pointing to the source file.
- `/import <path>` copies an external `.jsonl` session file into the active session directory.
- `/share` exports a temporary HTML file and publishes it as a GitHub gist via `gh gist create`.

## Compaction and branch summarization

Context compaction lives under `packages/coding-agent/src/core/compaction/` (`engine.blood`, `file_ops.blood`, `summary.blood`, `branch_summary.blood`). When token usage approaches the context window minus `reserveTokens` (default `16384`) and `compaction.enabled` is `true`, or when you run `/compact [instructions]` or RPC `compact`:

1. `find_cut_point` walks backward from the latest message until `keepRecentTokens` (default `20000`) is reached, stepping back further if needed so an assistant tool-call message is never separated from its following `ToolResult`.
2. `serialize_conversation` formats older messages before the cut point, truncating individual tool results at `2,000` characters (`TOOL_RESULT_MAX_CHARS`).
3. `extract_file_ops_from_entries` collects cumulative `read_files` and `modified_files` across the compacted span and prior chained compactions, deduplicating modified paths out of the read-only list and appending `<read-files>` and `<modified-files>` blocks plus `details` JSON.
4. A `compaction` entry is appended to the session JSONL, keeping the recent suffix verbatim.

When switching branches with summarization enabled, `prepare_branch_entries` and `generate_branch_summary` summarize the abandoned branch relative to the target ancestor and append a `branch_summary` entry with file-ops details.

## Live HTML export (`--export` and `/export`)

`packages/coding-agent/src/core/export_html/{lib,entries,tool_render,ansi,assets}.blood` renders standalone HTML directly from a live `SessionManager` (`render_session_manager_html`, `export_session_manager`) or from a `.jsonl` file on disk (`export_session_file`). Sidebar previews truncate on UTF-8 character boundaries.

- CLI runs `bloodypi --export <session.jsonl> [output.html]`.
- TUI runs `/export [output-path]` (writes `.jsonl` if the path ends in `.jsonl`, otherwise writes `.html`).
- RPC accepts `{"type":"export_html","outputPath":"...","theme":"dark|light"}`.

The generated HTML includes dark and light theme toggling, an interactive searchable and filterable tree sidebar (`All`, `User`, `Tools`), expand/collapse card controls, a session stats bar (including standalone `usage` entries), syntax-highlighted code blocks, and rendered edit diffs.

## JSON mode (`--mode json`)

`--mode json` runs a single prompt non-interactively and writes newline-delimited JSON to `stdout`:

1. The first line is the `SessionHeader` JSON object (`{"type":"session","version":3,...}`).
2. Each subsequent line is a serialized `AgentEvent` (`agent_start`, `turn_start`, `message_start`, `message_update`, `message_end`, `tool_execution_start`, `tool_execution_update`, `tool_execution_end`, `turn_end`, `agent_end`, or `agent_settled`).

## Typed 35-command RPC mode (`--mode rpc`)

The dedicated entry point `pi_coding_agent.rpc_entry.main` supplies `--mode rpc` before caller arguments and uses the same startup code as the CLI. Build it with `blood build pi_coding_agent.rpc_entry.main --release -o ./bloodypi-rpc`.

`packages/coding-agent/src/modes/rpc/` (`framing.blood`, `protocol.blood`, `handler.blood`, `live.blood`, `loop.blood`, `client.blood`) implements NDJSON RPC directly over `SessionRuntime` (`packages/coding-agent/src/core/runtime/{session_runtime,turn_execution,virtual_routing,prompt_assembly}.blood`). `packages/coding-agent/scripts/test/model_verify_tests.blood` also verifies `LiveQueues` FIFO delivery across `OneAtATime` and `All` modes with `verify.Model` and `verify.Sut`.

- **Strict LF-only framing (`LfLineReader`).** Splits strictly on `0x0A` (stripping an optional preceding `0x0D`) and never splits on Unicode line separators (`U+2028`, `U+2029`).
- **Request and response envelope.** Each line is a JSON object with a `"type"` field and an optional `"id"` string echoed in the response (`{"id":...,"type":"response","command":"...","success":true,"data":...}` or `"success":false,"error":"..."`). Invalid JSON, unknown commands, missing fields, and invalid field values return typed `RpcParseError` error responses without dropping the loop.
- **Live streaming and mid-turn queues.** `run_rpc_loop` runs commands on a worker that owns `SessionRuntime` while the reader keeps consuming `stdin`. Events and bash output are written as they are produced. `abort`, `abort_bash`, and `abort_retry` cancel the active turn immediately. While a turn streams, `RpcLive.begin_turn` exposes `pi_agent.loop.LiveQueues` so `steer`, `follow_up`, and `prompt` with `streamingBehavior` push messages (expanding prompt templates) and acknowledge immediately. `pi_agent.loop.run_agent_loop_live` drains steering and follow-up queues mid-turn using `DeliveryMode` (`OneAtATime` for `one-at-a-time`, `All` for `all`) configured from `settings.json`. Mid-turn steering skips remaining tool calls in the current turn with synthetic error results (`"Skipped due to queued user message."`).
- **Clean shutdown.** On `stdin` EOF, `run_rpc_loop` flushes remaining buffered input and shuts down `SessionRuntime` and all live MCP child processes.

All 35 supported `RpcCommand` types:

- **Prompting and execution (6).** `prompt` (supports `message`, optional `images: [{data, mimeType}]`, and `streamingBehavior` `"steer"` or `"followUp"`), `steer` (with optional `images`), `follow_up` (with optional `images`), `abort`, `bash` (`command`, optional `excludeFromContext`, optional `timeoutMs`), and `abort_bash`.
- **State and history (7).** `get_state`, `get_messages`, `get_entries` (optional `since` entry ID), `get_tree`, `get_last_assistant_text` (skips empty assistant messages only for `.Aborted`, `.Error`, and `.ToolUse`), `get_session_stats`, and `get_commands`.
- **Models and thinking (6).** `set_model` (`provider`, `modelId`), `cycle_model` (optional `direction` `"next"` or `"previous"`), `get_available_models`, `set_thinking_level` (`level`), `cycle_thinking_level`, and `get_available_thinking_levels`.
- **Session, branching, and reload (10).** `new_session` (optional `parentSession`), `switch_session` (`sessionPath`), `set_session_name` (`name`), `compact` (optional `customInstructions`), `export_html` (optional `outputPath`, `theme`), `get_fork_messages`, `fork` (`entryId`), `branch` (`entryId`, optional `summarize`, optional `customInstructions`), `clone`, and `reload`.
- **Queue and retry settings (6).** `set_steering_mode` (`"all"` or `"one-at-a-time"`), `set_follow_up_mode` (`"all"` or `"one-at-a-time"`), `clear_queue`, `set_auto_compaction` (`enabled`), `set_auto_retry` (`enabled`), and `abort_retry`.

### Subprocess client (`RpcClient`)

`packages/coding-agent/src/modes/rpc/client.blood` provides a linear `RpcClient` handle over `std.sys.IoChild` and `LfLineReader` for spawning and driving `bloodypi --mode rpc` from Blood code. Call `RpcClient.start` (or `RpcClient.start_command`) with `RpcClientOptions`, send typed commands (`request`, `prompt`, `prompt_and_wait`, `wait_for_settled`, `steer`, `follow_up`, `abort`, `abort_bash`, `abort_retry`, `get_state`, `bash`, `clear_queue`, `set_session_name`, `new_session`, `get_last_assistant_text`, `get_messages_json`), parse raw lines with `parse_rpc_response`, and release the child process with `RpcClient.close`.
