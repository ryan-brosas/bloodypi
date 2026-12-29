# CLI and interactive TUI

`bloodypi` provides a non-interactive CLI for scripts and pipelines, a JSON event stream mode, an RPC mode, and an interactive terminal UI.

## Subcommands

Run subcommands before any prompt text or `@file` arguments:

- `bloodypi auth <status|check|login|logout>`: Inspect or manage provider credentials.
- `bloodypi mcp <list|status>`: Inspect global and project MCP server definitions.
- `bloodypi install <source> [-l|--local]`: Add a package to `settings.json` and clone git sources into `~/.bloodypi/agent/git/`.
- `bloodypi remove <source> [-l|--local]` (or `bloodypi uninstall`): Remove a package from `settings.json`.
- `bloodypi update [source...]`: Pull fast-forward updates for installed git packages.
- `bloodypi list`: List globally and locally installed packages.
- `bloodypi config`: Print active configuration paths and settings.
- `bloodypi doctor`: Check Linux, Wayland clipboard, `$EDITOR`, CLI tools, and `~/.bloodypi/agent` health.

## CLI flags

Options support both `--flag value` and `--flag=value` syntax. Use `--` to stop option parsing so remaining arguments are treated as messages or `@file` attachments.

| Flag | Description |
| --- | --- |
| `--provider <name>` | Provider to search for `--model`. |
| `--model <pattern>` | Model ID, `provider/id`, or `pattern:<thinking>`. |
| `--api-key <key>` | Explicit API key overriding environment variables and `auth.json`. |
| `--system-prompt <text\|path>` | Override the default coding assistant system prompt. |
| `--append-system-prompt <text\|path>` | Append text or file contents to the system prompt (repeatable). |
| `--mode <mode>` | Output mode: `text` (default), `json`, or `rpc`. |
| `-p`, `--print` | Run non-interactively, print the response, and exit. |
| `-c`, `--continue` | Continue the most recent session for the current directory. |
| `-r`, `--resume` | Open the session picker to resume a previous session. |
| `--session <path\|id>` | Open a session by file path or full or partial ID. |
| `--session-id <id>` | Use or create a session with a specific ID. |
| `--fork <path\|id>` | Fork an existing session into the current directory. |
| `--session-dir <dir>` | Override the session storage directory. |
| `--agent-dir <dir>` | Override the agent config directory (default `~/.bloodypi/agent`). |
| `--no-session` | Run without saving a session file. |
| `-n`, `--name <name>` | Set the session display name. |
| `--models <patterns>` | Comma-separated model patterns for `Ctrl+P` cycling. |
| `-nt`, `--no-tools` | Disable all tools by default. |
| `-nbt`, `--no-builtin-tools` | Disable built-in tools (`read`, `edit`, `write`, `bash`, `grep`, `find`, `ls`). |
| `-t`, `--tools <tools>` | Comma-separated tool allowlist or `+name`/`-name` modifiers. |
| `-xt`, `--exclude-tools <tools>` | Comma-separated tool denylist. |
| `--thinking <level>` | Initial thinking level: `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`. |
| `-e`, `--extension <path>` | Load `builtin:<name>` extensions (external `.ts`/`.js` extensions are ignored with a warning). |
| `-ne`, `--no-extensions` | Disable extension discovery. |
| `--no-mcp` | Disable MCP server discovery and tools. |
| `--skill <path>` | Load a skill file or directory (repeatable). |
| `-ns`, `--no-skills` | Disable skill discovery. |
| `--prompt-template <path>` | Load a prompt template file or directory (repeatable). |
| `-np`, `--no-prompt-templates` | Disable prompt template discovery. |
| `--theme <path>` | Load a theme file or directory (repeatable). |
| `--use-theme <name>` | Set the initial interactive theme. |
| `--no-themes` | Disable theme discovery. |
| `-nc`, `--no-context-files` | Disable `AGENTS.md` and `CLAUDE.md` discovery. |
| `--export <file> [output]` | Export a JSONL session file to HTML and exit. |
| `--list-models [search]` | List models from authenticated providers, filtered by an optional search string. |
| `--verbose` | Print verbose startup diagnostics. |
| `--tui-mode <mode>` | TUI mode: `fullscreen` (default) or `regular`. |
| `-a`, `--approve` | Trust project-local `.bloodypi/` configuration for the current directory. |
| `-na`, `--no-approve` | Ignore trust-gated project-local configuration. |
| `--offline` | Disable automatic network operations such as catalog refresh. |
| `--doctor` | Run environment diagnostics and exit. |
| `-l`, `--local` | Scope `install` or `remove` to `.bloodypi/settings.json`. |
| `-h`, `--help` | Show CLI help and exit. |
| `-v`, `--version` | Show version and exit. |

You cannot combine `--fork` with `--session`, `--continue`, `--resume`, or `--no-session`. You cannot combine `--session-id` with `--session`, `--continue`, or `--resume`, or combine `--approve` with `--no-approve`.

## Print, JSON, and RPC modes

- **Text print mode (`-p` / `--print` or `--mode text`):** Reads piped `stdin`, `@file` attachments, and positional prompt arguments, runs the agent turn, writes the final assistant text to `stdout`, and exits.
- **JSON mode (`--mode json`):** Emits the session header JSON line followed by one JSON line per `AgentEvent` on `stdout`.
- **RPC mode (`--mode rpc`):** Reads newline-delimited JSON commands from `stdin` and writes JSON responses and events to `stdout`. See [sessions-and-rpc.md](sessions-and-rpc.md) for the command list.

## Interactive TUI layout

The interactive TUI renders in alternate-screen mode (`fullscreen` by default) with mouse tracking and Kitty keyboard protocol enabled:

1. **History viewport:** Scrollable list of user messages, assistant markdown responses, collapsible thinking blocks, syntax-highlighted code blocks, tool calls, diffs, and bash output. When empty and `quietStartup` is false, it shows the startup banner.
2. **Search bar (optional):** Appears between the history viewport and the editor when `Ctrl+F` is active, showing match count and index.
3. **Editor:** Bordered multi-line input box with `Message bloodypi (/ for commands, @ for files, ! for bash)...` placeholder.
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
| `/scoped-models [pattern]` | Open the `Ctrl+P` model cycling picker or update scoped patterns. |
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

## Editor shortcuts and input modes

### Line editing, kill ring, and undo

- `Enter`: Submit prompt, slash command, or bash command.
- `Shift+Enter`, `Alt+Enter`, `Ctrl+J`, or trailing `\` + `Enter`: Insert a newline without submitting.
- `Ctrl+K`: Kill text from the cursor to the end of the line and push it to the kill ring.
- `Ctrl+U`: Kill text from the cursor to the start of the line and push it to the kill ring.
- `Ctrl+W` or `Alt+Backspace`: Delete the previous word and push it to the kill ring.
- `Ctrl+Y` or `Alt+Y`: Yank from the kill ring and rotate it.
- `Ctrl+Z` or `Ctrl+_` (also `Ctrl+/` or `Ctrl+-` on some terminals): Undo the last edit.
- `Ctrl+Shift+Z`: Redo an undone edit.
- `Up` / `Down`: Navigate input history when the editor has a single line.
- Large pastes (10 or more lines, or 1000 or more bytes) collapse into `[Pasted ~N lines #id]` markers that expand on submit.

### Model, thinking, and session actions

Default bindings (customizable in `keybindings.json`):

- `Shift+Tab` or `Ctrl+P`: Cycle thinking level (`off` through `max`).
- `Ctrl+L`: Open the model picker overlay (`model_picker`).
- `Ctrl+T`: Toggle thinking block visibility (`toggle_thinking`).
- `Ctrl+O`: Toggle tool output expansion (`toggle_tools`).
- `Ctrl+G`: Open the current draft in `$VISUAL`, `$EDITOR`, or `vi` (`external_editor`).
- `Ctrl+X`: Copy the last assistant message (`copy_last`).
- `Escape`: Close the active overlay (restoring previewed theme) or abort an active stream (`abort`).
- `Ctrl+C`: Clear non-empty editor input, abort an active stream, or press twice when idle to exit.
- `Ctrl+D`: Exit when the editor is empty (`quit`).

### Bash mode (`!` and `!!`)

- `!<command>`: Execute `<command>` in a shell and include its output in the conversation context.
- `!!<command>`: Execute `<command>` in a shell without adding its output to the conversation context.

### Autocomplete and scrollback search

- **Slash autocomplete:** Typing `/` at the start of the editor opens command suggestions. Use `Up`, `Down`, or `Tab` to navigate, `Enter` to select, and `Escape` to dismiss.
- **File autocomplete:** Typing `@` opens file path suggestions from the workspace. Use `Up`, `Down`, `Tab`, and `Enter` to insert the selected path.
- **Scrollback search (`Ctrl+F`):** Opens the search bar. Type to filter matching history blocks; press `Enter`, `Down`, or `Ctrl+N` for the next match, `Up` or `Ctrl+P` for the previous match, and `Escape` to close.

## Scrolling and overlays

- **Keyboard scrolling:** `PageUp` and `PageDown` scroll by one viewport height. `Shift+Up`/`Down`, `Ctrl+Up`/`Down`, or `Alt+Up`/`Down` scroll by 3 lines. `Home` and `End` jump to the top or bottom (and re-enable tail-following) when the editor is empty or `Ctrl` is held.
- **Mouse scrolling and scrollbar drag:** Mouse wheel scrolls 3 lines in history or 1 to 3 items inside overlays. Clicking and dragging on the rightmost 2 columns of the history viewport drags the scrollbar thumb to jump proportionally through scrollback.
- **Overlays:** Built-in overlays include `ModelPicker`, `SessionPicker`, `TreeNav`, `SlashAutocomplete`, `FileAutocomplete`, `Help`, `LoginPicker`, `LogoutPicker`, `SettingsMenu`, `ThemePicker`, `ThinkingPicker`, `ForkPicker`, `ScopedModelsPicker`, `TrustPicker`, `Hotkeys`, and `EasterEgg`. Clicking the backdrop or pressing `Escape` closes the active overlay.

## Easter eggs

- `/armin`: Renders the 31x36 Armin XBM bitmap.
- `/3d`: Renders a rotating, flying 3D BloodyPi crimson/ember voxel logo.
- `/radius`: Morphs the 3D BloodyPi emblem into the Radius mark.

## Terminal and tmux setup

- **Colors and keyboard:** `bloodypi` enables Kitty keyboard protocol and Truecolor rendering when supported by `TERM` and `COLORTERM` (`truecolor` or `24bit`). In `tmux`, enable truecolor passthrough (`set -g default-terminal "tmux-256color"` and `set -ga terminal-overrides ",xterm-256color:Tc"`) and `set -s extended-keys on` for `Shift+Enter` and modified keys.
- **Clipboard on Linux:** `bloodypi` prefers `wl-copy` and `wl-paste` when `WAYLAND_DISPLAY` is set, falling back to `xclip -selection clipboard` and `xsel --clipboard`, as well as OSC 52 sequences.
- **Diagnostics:** Run `bloodypi doctor` (or `bloodypi --doctor`) to verify `WAYLAND_DISPLAY`, `wl-copy`, `wl-paste`, `$EDITOR`, `rg`, `fd`, `git`, `xdg-open`, and Omarchy theme directories.
