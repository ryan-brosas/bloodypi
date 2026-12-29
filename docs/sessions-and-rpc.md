# Sessions, export, JSON, and RPC

`bloodypi` persists conversations as append-only JSONL v3 trees, supports branching and compaction, exports standalone HTML reports, and exposes JSON and RPC automation modes.

## JSONL v3 session format and storage

Sessions are stored under `~/.bloodypi/agent/sessions/<cwd-slug>/` (or `--session-dir`). The `<cwd-slug>` encodes the normalized working directory by replacing path separators with `-` wrapped in `--` (for example, `/home/user/proj` becomes `--home-user-proj--`).

Line 1 of each `.jsonl` file is the session header:

```json
{"type":"session","version":3,"id":"...","timestamp":"2026-01-01T00:00:00Z","cwd":"/path/to/repo"}
```

Subsequent lines are `SessionEntry` records linked by `id` and `parentId`:

- `message`: User, assistant, tool result, or custom message (`v2` `hookMessage` roles migrate to `custom` on load).
- `thinking_level_change`: Records `thinkingLevel` changes.
- `model_change`: Records `provider` and `modelId` switches.
- `compaction`: Stores `summary`, `first_kept_entry_id`, and `tokens_before`.
- `branch_summary`: Stores a summary created when switching branches (`from_id`, `summary`).
- `custom` / `custom_message`: Custom structured records.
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

Every entry points to its `parentId`, forming a tree. Navigating to an earlier entry creates a new branch without overwriting existing history.

- `/tree`: Open the `TreeNav` overlay to inspect the session tree, filter nodes (`Default`, `NoTools`, `UserOnly`, `LabeledOnly`, `All`), and branch to any entry.
- `/label <text>`: Attach a label to the current session entry so it stands out in `/tree`.
- `/name <name>`: Set or update the session's human-readable name.
- `/fork`: Open `ForkPicker` (or fork immediately) to branch from a previous user turn into a new session.
- `/clone`: Duplicate the current session to a new `.jsonl` file with `parentSession` pointing to the source file.
- `/import <path>`: Copy an external `.jsonl` session file into the active session directory.
- `/share`: Export a temporary HTML file and publish it as a GitHub gist via `gh gist create`.

## Compaction

When conversation tokens approach the context window limit (and `autoCompact` is enabled), or when you run `/compact [instructions]`:

1. `find_compaction_cut_point` walks backward from the latest message until `keepRecentTokens` (default `20000`) is reached, walking further back if needed so an assistant tool-call message is never separated from its following `ToolResult`.
2. Older messages before the cut point are summarized using the compaction prompt and any custom instructions.
3. A `compaction` entry is appended to the session JSONL, preserving the recent suffix verbatim.

## HTML export (`--export` and `/export`)

Export a session to a standalone dark/light HTML file from the CLI or TUI:

- CLI: `bloodypi --export <session.jsonl> [output.html]`
- TUI: `/export [output-path]` (writes `.jsonl` if the path ends in `.jsonl`, otherwise writes `.html`).

The generated HTML includes dark/light theme support, an interactive tree sidebar, syntax-highlighted code blocks, and rendered edit diffs.

## JSON mode (`--mode json`)

`--mode json` runs a single prompt non-interactively and writes newline-delimited JSON to `stdout`:

1. The first line is the `SessionHeader` JSON object (`{"type":"session","version":3,...}`).
2. Each subsequent line is a serialized `AgentEvent` (`agent_start`, `turn_start`, `message_start`, `message_update`, `message_end`, `tool_execution_start`, `tool_execution_update`, `tool_execution_end`, `turn_end`, `agent_end`, or `agent_settled`).

## RPC mode (`--mode rpc`)

`--mode rpc` reads one JSON command per line from `stdin` and writes JSON responses and streamed `AgentEvent` lines to `stdout`. Each request may include an optional `"id"` string that is echoed in the response.

Supported RPC `type` commands:

- **Prompting and control:** `prompt`, `steer`, `follow_up`, `abort`, `bash`, `abort_bash`.
- **State and history:** `get_state`, `get_messages`, `get_entries`, `get_tree`, `get_last_assistant_text`, `get_session_stats`, `get_commands`.
- **Models and thinking:** `set_model`, `cycle_model`, `get_available_models`, `set_thinking_level`, `cycle_thinking_level`, `get_available_thinking_levels`.
- **Session management:** `new_session`, `switch_session`, `set_session_name`, `compact`, `export_html`, `get_fork_messages`, `fork`, `clone`.
- **Queue and retry settings:** `set_steering_mode`, `set_follow_up_mode`, `clear_queue`, `set_auto_compaction`, `set_auto_retry`, `abort_retry`.
