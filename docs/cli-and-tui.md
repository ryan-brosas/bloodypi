# CLI and interactive TUI

`bloodypi` provides a non-interactive CLI for scripts and pipelines, a JSON event stream mode, a 35-command NDJSON RPC mode, 12 built-in coding tools, and an interactive terminal UI.

## Subcommands

Run subcommands before any prompt text or `@file` arguments (`packages/coding-agent/src/cli/`):

- `bloodypi auth <status|check|login|logout>`: Inspect or manage provider credentials (`std.Redacted` storage and `auth_guidance` hints).
- `bloodypi mcp <list|status|tools [server]|call <qualified_name> [args_json]|resources [server]>`: Inspect trust-gated MCP servers, list tools or resources, or call a qualified tool directly.
- `bloodypi install <source> [-l|--local]`: Add a package to `settings.json` and clone git sources into `~/.bloodypi/agent/git/`.
- `bloodypi remove <source> [-l|--local]` (or `bloodypi uninstall`): Remove a package from `settings.json`.
- `bloodypi update [source...]`: Pull fast-forward updates for installed git packages.
- `bloodypi list`: List globally and locally installed packages.
- `bloodypi config [show|trust <status|allow|deny|clear> [path]|doctor]`: Print active configuration paths and settings, manage ancestor-walk project trust entries in `trust.json`, or run diagnostics.
- `bloodypi schemas <list|print|generate|check>`: Print, generate, or drift-check the JSON Schemas for `settings.json`, `keybindings.json`, `mcp.json`, `models.json`, and themes. Committed copies live in `packages/coding-agent/schemas/`; point `"$schema"` at one for editor completion.
- `bloodypi doctor`: Check Linux, Wayland clipboard, `$EDITOR`, CLI tools, and `~/.bloodypi/agent` health.
- `bloodypi bloodmode <eval|mesh|declarations|memory|actors|tasks> [options]`: Execute Lua 5.1 scripts or inspect the persistent bloodmode runtime.
- `bloodypi jobs <start|list|status|tail|wait|stop|close|serve> [options]`: Manage background OS jobs and batch supervisors (`pi_jobs`).
- `bloodypi map <sketch|focus|dwell|impact|bend|sync|status> [options]`: Run foveated repository cartography (`pi_repomap`).
- `bloodypi review [options]`: Run structural diff review, boundary policy checks, and pre-commit hook installation (`pi_review`).

## CLI flags

Options support both `--flag value` and `--flag=value` syntax. Use `--` to stop option parsing so remaining arguments are treated as messages or `@file` attachments.

| Flag | Description |
| --- | --- |
| `--provider <name>` | Provider to search for `--model`. |
| `--model <pattern>` | Model ID, `provider/id`, virtual model alias, or `pattern:<thinking>`. For ambiguous IDs, specify a provider. A known provider can also serve a custom ID. |
| `--api-key <key>` | Explicit API key (sealed in `std.Redacted<str>`) overriding environment variables and `auth.json`. |
| `--system-prompt <text\|path>` | Override the default coding assistant system prompt. |
| `--append-system-prompt <text\|path>` | Append text or file contents to the system prompt (repeatable). |
| `--mode <mode>` | Output mode: `text` (default), `json`, or `rpc`. |
| `-p`, `--print` | Run non-interactively, print the response, and exit. |
| `-c`, `--continue` | Continue the most recent session for the current directory. |
| `-r`, `--resume` | Open the session picker to resume a previous session. Interactive mode only; print, JSON, and RPC modes exit with an error. |
| `--session <path\|id>` | Open a session by file path or full or partial ID. |
| `--session-id <id>` | Use or create a session with a specific ID. |
| `--fork <path\|id>` | Fork an existing session into the current directory. |
| `--session-dir <dir>` | Override the session storage directory. |
| `--agent-dir <dir>` | Select a profile before or after the subcommand. The last profile option before `--` wins. A value supplied to another option stays literal. Relative paths resolve from the startup directory. The default is `~/.bloodypi/agent`. |
| `--no-session` | Run without saving a session file. |
| `-n`, `--name <name>` | Set the session display name. Leading and trailing spaces are trimmed. Blank names are rejected. |
| `--models <patterns>` | Ordered model patterns for `Ctrl+P` and RPC `cycle_model`. Overrides `enabledModels`. Use commas to separate patterns and an optional `:level` to set thinking per model. |
| `-nt`, `--no-tools` | Disable all tools by default. |
| `-nbt`, `--no-builtin-tools` | Disable built-in tools (`read`, `bash`, `edit`, `write`, `grep`, `find`, `ls`, `tool_search`, `bloodmode`, `jobs`, `map`, `review`). |
| `-t`, `--tools <tools>` | Use a comma-separated allowlist or a list of exact `+name`/`-name` modifiers. Mixing the forms or using wildcards in modifiers is an error. |
| `-xt`, `--exclude-tools <tools>` | Comma-separated tool denylist. |
| `--thinking <level>` | Initial thinking level: `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`. |
| `-e`, `--extension <path>` | Load `builtin:<name>` extensions (external `.ts`/`.js` extensions are ignored with a warning). |
| `-ne`, `--no-extensions` | Disable extension discovery. |
| `--no-mcp` | Disable MCP server discovery and tools. |
| `--skill <path>` | Load a skill file or directory (repeatable). |
| `-ns`, `--no-skills` | Skip automatic skill discovery. Explicit `--skill` paths still load. |
| `--prompt-template <path>` | Load a prompt template file or directory (repeatable). |
| `-np`, `--no-prompt-templates` | Skip automatic prompt discovery. Explicit `--prompt-template` paths still load. |
| `--theme <path>` | Load a theme file or directory (repeatable). |
| `--use-theme <name>` | Set the initial interactive theme. |
| `--no-themes` | Disable theme discovery. |
| `-nc`, `--no-context-files` | Disable `AGENTS.md` and `CLAUDE.md` discovery. |
| `--export <file> [output]` | Export a JSONL session file to HTML and exit. |
| `--list-models [search]` | List chat and virtual models from authenticated providers, filtered by an optional search string. |
| `--verbose` | Print verbose startup diagnostics. |
| `--tui-mode <mode>` | TUI mode: `fullscreen` (default) or `regular`. |
| `--codemode-mode <mode>` | Codemode tool mode: `off`, `on` (default), or `only`. |
| `--codemode-inline-budget <n>` | Inline byte budget for codemode responses. |
| `-a`, `--approve` | Trust project-local `.bloodypi/` and `.mcp.json` configuration for the current run. |
| `-na`, `--no-approve` | Ignore trust-gated project-local configuration for the current run. |
| `--offline` | Disable automatic network operations such as catalog refresh. |
| `--doctor` | Run environment diagnostics and exit. |
| `-l`, `--local` | Scope `install` or `remove` to `.bloodypi/settings.json`. |
| `-h`, `--help` | Show CLI help and exit. |
| `-v`, `--version` | Show version and exit. |

You cannot combine `--fork` with `--session`, `--continue`, `--resume`, or `--no-session`. You cannot combine `--session-id` with `--session`, `--continue`, or `--resume`, or combine `--approve` with `--no-approve`.

## Built-in tools

`packages/coding-agent/src/core/tools/` and `packages/coding-agent/src/extensions/` provide 12 built-in tools registered in `ToolRegistry` and `ToolCatalog` with single-source `pi_schema` input and output schemas:

| Tool | Behavior and guarantees |
| --- | --- |
| `read` | Streams text in 64 KiB chunks. Applies `offset` and `limit` before the 2,000-line and 50 KiB caps. A final newline creates an addressable empty row. Continuation notices count file rows, while truncation totals measure the selected text. Sniffs image magic bytes (`PNG`, `JPEG`, `GIF`, `WebP`, `BMP`) in pure Blood (`image_process.blood`), applies JPEG and WebP EXIF orientation transforms, converts BMP, resizes large images with Lanczos resampling (default `2000x2000`, `4.5 MiB` base64 cap), and emits native image blocks. |
| `edit` | Applies one or more atomic text replacements (`edits: [{oldText, newText}]`) against the original file (`edit_diff.blood`), preserves UTF-8 BOM and CRLF line endings, serializes concurrent mutations per canonical file path through `FileMutationQueue`, and returns structured unified diffs. |
| `write` | Creates missing parent directories, checks cancellation, and serializes writes through `FileMutationQueue`. |
| `bash` | Runs commands in an isolated process group with cancellation and optional `timeout`, streams output through `OutputAccumulator` with UTF-8 boundary holdback, spills full output to a temp file when exceeding display bounds (`2,000` lines / `50 KiB`), and returns up to `1 MiB` (`1,048,576` B) of head/tail structured JSON output plus `full_output_path`. |
| `grep` | Regex and literal content search with glob filtering, gitignore support, and cancellation. Like Pi, each displayed line is limited to 500 UTF-16 code units without splitting a character. The overall output limit remains 50 KiB. |
| `find` | Glob-based file discovery with gitignore support, cancellation, and bounded output. |
| `ls` | Case-insensitive sorted directory listing including dotfiles, with cancellation and bounded output. |
| `tool_search` | BM25 and fuzzy discovery over deferred built-in and MCP tools; activates matching tools in `ToolCatalog` so their full schemas appear on the next turn. |
| `bloodmode` | Sandboxed Lua 5.1 codemode execution, `models.*` calls, branch-scoped `store`/`load`, CAS mesh, SQLite index, actors, memory, and detached tasks. See [packages-mcp-codemode.md](packages-mcp-codemode.md). |
| `jobs` | Background OS job runner and 1 MiB stream spooler. See [packages-jobs.md](packages-jobs.md). |
| `map` | Foveated repository cartography and impact analysis. See [packages-repomap.md](packages-repomap.md). |
| `review` | Structural diff review and architectural boundary policy gating. See [packages-review.md](packages-review.md). |

## Print, JSON, and RPC modes

Text and JSON modes trim piped stdin, then append the `@file` text and first positional message with no extra separator. Attachments apply only to that first turn. Quote a multi-word prompt to keep it together. For example, `bloodypi -p "Read the logs" "Summarize the errors"` sends two prompts in one session.

- **Text mode** (`-p`, `--print` or `--mode text`) writes the final assistant reply to `stdout`. If any turn fails, it reports the error on `stderr`, skips the remaining prompts and exits with a nonzero status.
- **JSON mode** (`--mode json`) writes one session header followed by one JSON line per `AgentEvent` across all turns.
- **RPC mode** (`--mode rpc`) reads newline-delimited JSON commands from `stdin` and writes JSON responses and events to `stdout`. See [sessions-and-rpc.md](sessions-and-rpc.md) for all 35 commands.

## Interactive TUI layout

The interactive TUI renders in alternate-screen mode (`fullscreen` by default) with mouse tracking and Kitty keyboard protocol enabled, bridged to `SessionRuntime` through `packages/coding-agent/src/modes/interactive/`:

1. **History viewport:** Scrollable list of user messages, assistant markdown responses, collapsible thinking blocks, syntax-highlighted code blocks, tool calls, diffs, and bash output. When empty and `quietStartup` is false, it shows the startup banner.
2. **Search bar (optional):** Appears between the history viewport and the editor when `Ctrl+F` is active, showing match count and index.
3. **Editor** grows as you type. It shows up to seven lines in a 24-row terminal. The limit is 30% of terminal height rounded down, or five lines if that is more and space allows. Longer drafts scroll to keep the caret visible.
4. **Footer:** Displays current `provider/model`, thinking level, session name, token counts, cost, git branch, and status notices.

## Slash commands

Type `/` at the start of the editor to trigger autocomplete, or submit a command directly:

| Command | Action |
| --- | --- |
| `/help` | Open the help overlay with keybindings and slash commands. |
| `/clear` | Clear the visible message history. |
| `/new` | Start a new empty session. |
| `/model [pattern]` | Open the model picker overlay or switch directly by ID or pattern. |
| `/thinking [level]` | Open the thinking level picker or set `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, or `max`. |
| `/compact [instructions]` | Request context compaction with optional instructions. |
| `/settings` | Open the interactive settings menu. |
| `/tree` | Open the session tree navigation overlay. |
| `/scoped-models [pattern]` | Open the model scope picker or replace the scope for `Ctrl+P` and `/model` suggestions. The picker still lists all available models. |
| `/export [path]` | Export the current session to HTML (or JSONL if ending in `.jsonl`). |
| `/import <path>` | Import an external JSONL session into the current session directory. |
| `/share` | Upload a temporary HTML export as a GitHub gist via `gh gist create`. |
| `/bug [description]` | Collect a sanitized bug report. |
| `/copy` | Copy the last assistant message to the system clipboard. |
| `/name <name>` | Rename the current session. |
| `/label <text>` | Attach a label to the current session entry. |
| `/session` | Display session statistics and token totals. |
| `/changelog` | Display changelog entries. |
| `/hotkeys` | Open the full keyboard shortcuts overlay. |
| `/fork` | Fork the session from a prior user turn. |
| `/clone` | Duplicate the current session to a new file. |
| `/trust [yes\|no]` | Open the project trust picker or save trust for the current directory. |
| `/login [provider]` | Open the provider login picker or log in directly. |
| `/logout [provider]` | Open the provider logout picker or remove credentials. |
| `/resume` | Open the session picker to switch sessions. |
| `/reload` | Reload keybindings, skills, prompt templates, and themes. |
| `/mcp [args]` | Manage or inspect MCP servers. |
| `/theme [name]` | Open the live-preview theme picker or switch themes directly. |
| `/show-images` | Toggle inline terminal image rendering. |
| `/armin` | Display the animated Armin XBM bitmap overlay. |
| `/3d` | Display the animated 3D BloodyPi logo overlay. |
| `/radius` | Display the animated BloodyPi-to-Radius morph overlay. |
| `/quit`, `/exit` | Exit `bloodypi`. |

In a Kitty-compatible terminal, the fullscreen TUI shows PNG, JPEG, GIF and WebP images from live and restored messages. It converts JPEG, GIF and WebP to PNG before sending them. Use `/show-images` to toggle display or set `PI_IMAGE_PROTOCOL=none` to disable the protocol. Set `PI_IMAGE_PROTOCOL=kitty` to enable it if detection misses a compatible terminal. With images disabled, the scrollback shows a text description.

## Editor shortcuts and input modes

### Line editing, kill ring, and undo

- `Enter` submits a prompt, slash command or bash command. During a turn a new prompt steers the agent.
- `Alt+Enter` submits when idle and queues a follow-up during a turn. `Alt+Up` returns pending steering and follow-ups to the editor before the current draft. Any unconsumed prompts return when the turn finishes.
- `Shift+Enter` or `Ctrl+J` inserts a newline. Pressing `Enter` immediately after a `\` replaces it with a newline and keeps the text after the caret.
- `Ctrl+Left` and `Ctrl+Right` move by word. `Ctrl+W` or `Alt+Backspace` removes the previous word. `Alt+D` or `Alt+Delete` removes the next word. These shortcuts use dictionaries for Chinese, Japanese, Thai, Lao, Khmer and Burmese. For example, pressing `Ctrl+W` at the end of `你好世界` leaves `你好`.
- `Ctrl+K` and `Ctrl+U` cut to the end or start of the line. `Ctrl+Y` pastes the last cut. `Alt+Y` rotates through previous cuts immediately after a yank.
- `Ctrl+Z` or `Ctrl+_` (also `Ctrl+/` or `Ctrl+-` on some terminals) undoes an edit. `Ctrl+Shift+Z` redoes it.
- `Up` on the first line goes to the start of a draft. Another `Up` recalls the previous prompt. `Down` on the last line of a recalled prompt moves toward the saved draft. History keeps the 100 most recent distinct nonempty prompts. [Explicit history shortcuts](themes-and-keybindings.md#keybindings-keybindingsjson) work from inside a draft and preserve the caret.
- Pasting converts CRLF and CR to line breaks and tabs to four spaces. More than 10 lines or 1,000 UTF-16 code units collapse into a marker such as `[paste #1 +11 lines]` or `[paste #1 1001 chars]`. Each marker moves and deletes as one unit. Submitting expands the full text.

### Model, thinking, and session actions

These defaults can be changed in `keybindings.json`.

- `Shift+Tab` cycles the thinking level. Models without reasoning support use `off`.
- `Ctrl+P` cycles forward through the selected scope and `Ctrl+Shift+P` cycles backward. The picker retains the full available catalog.
- `Ctrl+L`: Open the model picker overlay (`model_picker`).
- `Ctrl+T`: Toggle thinking block visibility (`toggle_thinking`).
- `Ctrl+O`: Toggle tool output expansion (`toggle_tools`).
- `Ctrl+G` opens the full draft, including expanded pastes, in `$VISUAL`, `$EDITOR`, or `vi`. Undo restores the original draft and its markers.
- `Ctrl+X`: Copy the last assistant message (`copy_last`).
- `Escape`: Close the active overlay (restoring previewed theme) or abort an active stream (`abort`).
- `Ctrl+C` clears a nonempty draft. Undo restores it. With an empty draft, it aborts an active stream or exits when pressed twice while idle.
- `Ctrl+D` deletes forward in a nonempty draft and exits when the editor is empty.

### Bash mode (`!` and `!!`)

- `!<command>`: Execute `<command>` in a shell and include its output in the conversation context.
- `!!<command>`: Execute `<command>` in a shell without adding its output to the conversation context.

### Autocomplete and scrollback search

- **Slash autocomplete:** Typing `/` after optional leading whitespace opens suggestions. Use `Up` and `Down` to navigate. `Tab` completes a command for further editing. `Enter` runs it and `Escape` dismisses suggestions. `autocompleteMaxVisible` controls the page size.
- After `/model`, `/thinking`, `/login` or `/mcp`, type a space to see arguments. For example, `/model codex gpt` searches across provider and model names within the active scope. `/mcp reconnect ` lists configured servers. Use `Tab` to accept a suggestion and keep editing.
- **File autocomplete:** Typing `@` at a token boundary opens workspace suggestions. `Tab` or `Enter` completes the current path, preserving text after the caret and quoting paths that contain spaces.
- **Scrollback search (`Ctrl+F`):** Opens the search bar. Type to filter matching history blocks; press `Enter`, `Down`, or `Ctrl+N` for the next match, `Up` or `Ctrl+P` for the previous match, and `Escape` to close.

## Scrolling and overlays

- **Keyboard scrolling:** `PageUp` and `PageDown` scroll by one viewport height. `Shift+Up`/`Down` and `Ctrl+Up`/`Down` scroll by 3 lines. `Home` and `End` jump to the top or bottom (and re-enable tail-following) when the editor is empty or `Ctrl` is held.
- **Mouse scrolling and scrollbar drag:** Wheel scrolling starts at one line and accelerates up to six during repeated gestures. Local macOS terminals supply their own acceleration. Overlays scroll by one to three items. Clicking and dragging on the rightmost 2 columns of the history viewport drags the scrollbar thumb to jump proportionally through scrollback.
- **Overlays:** Built-in overlays include `ModelPicker`, `SessionPicker`, `TreeNav`, `SlashAutocomplete`, `FileAutocomplete`, `Help`, `LoginPicker`, `LogoutPicker`, `SettingsMenu`, `ThemePicker`, `ThinkingPicker`, `ForkPicker`, `ScopedModelsPicker`, `TrustPicker`, `Hotkeys`, and `EasterEgg`. Clicking the backdrop or pressing `Escape` closes the active overlay.

## Easter eggs

- `/armin`: Renders the 31x36 Armin XBM bitmap.
- `/3d`: Renders a rotating, flying 3D BloodyPi crimson/ember voxel logo.
- `/radius`: Morphs the 3D BloodyPi emblem into the Radius mark.

## Terminal and tmux setup

- **Colors and keyboard:** `bloodypi` enables Kitty keyboard protocol and Truecolor rendering when supported by `TERM` and `COLORTERM` (`truecolor` or `24bit`). In `tmux`, enable truecolor passthrough (`set -g default-terminal "tmux-256color"` and `set -ga terminal-overrides ",xterm-256color:Tc"`) and `set -s extended-keys on` for `Shift+Enter` and modified keys.
- **Clipboard on Linux:** `bloodypi` prefers `wl-copy` and `wl-paste` when `WAYLAND_DISPLAY` is set, falling back to `xclip -selection clipboard` and `xsel --clipboard`, as well as OSC 52 sequences.
- **Diagnostics:** Run `bloodypi doctor` (or `bloodypi --doctor`) to verify `WAYLAND_DISPLAY`, `wl-copy`, `wl-paste`, `$EDITOR`, `rg`, `fd`, `git`, `xdg-open`, and Omarchy theme directories.
