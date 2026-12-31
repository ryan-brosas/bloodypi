# Themes, keybindings, and settings

Customize `bloodypi` appearance, shortcuts, runtime defaults, and environment variables through JSON files and Omarchy desktop themes.

## Built-in OkHSL palettes

`bloodypi` ships with two built-in themes, `dark` (default) and `light`, defined in `packages/tui/src/colors.blood` using perceptual OkHSL color values converted to 24-bit RGB. Both palettes populate tokens for core chrome, message blocks, tool status backgrounds, markdown elements, word-level diffs, syntax highlighting, thinking-level borders, bash mode, and HTML export.

## Custom JSON themes

Place custom theme files at:

- Project scope: `<cwd>/.bloodypi/themes/<name>.json` (requires project trust)
- User scope: `~/.bloodypi/agent/themes/<name>.json`

You can also pass `--theme <path>` on the CLI. Project themes take precedence over user themes with the same name when the project is trusted.

A custom theme JSON document supports:

- `appearance`: `"dark"` (default) or `"light"`, which sets the base palette before overrides are applied.
- `vars`: Named color aliases that can reference `#rrggbb` hex strings, `okhsl(H S% L%)` strings, or other `vars` keys (up to 16 levels of indirection).
- `colors`: Semantic token overrides such as `accent`, `border`, `borderAccent`, `borderMuted`, `success`, `error`, `warning`, `muted`, `dim`, `text`, `thinkingText`, `selectedBg`, `scrollbarTrack`, `scrollbarThumb`, `searchMatchBg`, `searchMatchText`, `userMessageBg`, `userMessageText`, `customMessageBg`, `customMessageText`, `customMessageLabel`, `toolPendingBg`, `toolSuccessBg`, `toolErrorBg`, `toolTitle`, `toolOutput`, `mdHeading`, `mdLink`, `mdLinkUrl`, `mdCode`, `mdCodeBlock`, `mdCodeBlockBorder`, `mdQuote`, `mdQuoteBorder`, `mdHr`, `mdListBullet`, `toolDiffAdded`, `toolDiffRemoved`, `toolDiffContext`, `syntaxComment`, `syntaxKeyword`, `syntaxFunction`, `syntaxVariable`, `syntaxString`, `syntaxNumber`, `syntaxType`, `syntaxOperator`, `syntaxPunctuation`, `thinkingOff`, `thinkingMinimal`, `thinkingLow`, `thinkingMedium`, `thinkingHigh`, `thinkingXhigh`, `thinkingMax`, and `bashMode`.
- `export`: HTML export overrides (`pageBg`, `cardBg`, `infoBg`).

Example custom theme:

```json
{
	"appearance": "dark",
	"vars": {
		"primary": "okhsl(295 50% 67%)",
		"surface": "#1c1e26"
	},
	"colors": {
		"accent": "primary",
		"borderAccent": "primary",
		"userMessageBg": "surface"
	}
}
```

## Omarchy `colors.toml` sync

On Linux, `bloodypi` reads Omarchy `colors.toml` theme palettes directly:

- Current system theme (`omarchy` or unnamed): `~/.config/omarchy/current/theme/colors.toml` (respecting `XDG_CONFIG_HOME`).
- Named Omarchy themes: `~/.config/omarchy/themes/<name>/colors.toml` and `/usr/share/omarchy/themes/<name>/colors.toml`.

Run `bloodypi doctor` to verify that Omarchy theme directories are detected.

## Live preview with `/theme`

Run `/theme` in the interactive TUI to open the `ThemePicker` overlay. Moving the selection with arrow keys or mouse scroll previews each theme immediately on the live UI. Press `Enter` to confirm, or press `Escape` to cancel and restore the previous theme. Run `/theme <name>` to switch directly without opening the picker.

## Keybindings (`keybindings.json`)

Edit `~/.bloodypi/agent/keybindings.json` and run `/reload` to apply changes. Each action takes one key or an array of alternatives. Every valid alternative works. Use `[]` to disable the action. Omitting an action keeps its defaults. The startup banner and `/hotkeys` reflect the loaded shortcuts.

To keep both model picker shortcuts and use `Ctrl+P` and `Ctrl+N` for prompt history, save the following JSON.

```json
{
  "app.model.select": ["ctrl+e", "ctrl+l"],
  "app.model.cycleForward": [],
  "tui.editor.historyPrevious": "ctrl+p",
  "tui.editor.historyNext": "ctrl+n"
}
```

Explicit history keys take priority over model cycling in the editor, even when no prompt is available. An open picker handles its own navigation first. The canonical dotted name wins over a legacy alias. Matching ignores modifier order, letter case and lock flags. `parse_keybindings_with_diagnostics` in `packages/coding-agent/src/core/keybindings.blood` reports invalid entries and conflicting user assignments. `packages/tui/src/keybindings.blood` defines the shared defaults.

| Action | Keys accepted in JSON | Default |
| --- | --- | --- |
| Submit a prompt | `submit`, `tui.input.submit` | `enter` |
| Insert a newline | `newline`, `newLine`, `tui.input.newLine` | `shift+enter`, `ctrl+j` |
| Abort or close overlay | `abort`, `interrupt`, `app.interrupt` | `escape` |
| Clear input or abort | `clear`, `app.clear` | `ctrl+c` |
| Exit when the editor is empty | `quit`, `exit`, `app.exit` | `ctrl+d` |
| Next model | `cycle_model_forward`, `cycleModelForward`, `app.model.cycleForward` | `ctrl+p` |
| Previous model | `cycle_model_backward`, `cycleModelBackward`, `app.model.cycleBackward` | `shift+ctrl+p` |
| Open model picker | `model_picker`, `selectModel`, `app.model.select` | `ctrl+l` |
| Cycle thinking level | `cycle_thinking`, `cycleThinking`, `cycleThinkingLevel`, `app.thinking.cycle` | `shift+tab` |
| Toggle thinking blocks | `toggle_thinking`, `toggleThinking`, `app.thinking.toggle` | `ctrl+t` |
| Toggle tool output | `toggle_tools`, `expandTools`, `app.tools.expand` | `ctrl+o` |
| Open session tree | `tree`, `app.session.tree` | Unbound |
| Fork session | `fork`, `app.session.fork` | Unbound |
| Resume session | `resume`, `app.session.resume` | Unbound |
| Open external editor | `external_editor`, `externalEditor`, `app.editor.external` | `ctrl+g` |
| Copy last assistant message | `copy_last`, `copyLast`, `app.message.copy` | `ctrl+x` |
| Steer during a turn | `steer`, `app.message.steer` | `enter` |
| Queue a follow-up | `follow_up`, `followUp`, `app.message.followUp` | `alt+enter` |
| Return queued messages to the editor | `dequeue`, `app.message.dequeue` | `alt+up` |
| Scroll up | `scroll_up`, `scrollUp`, `tui.editor.scrollUp` | `ctrl+up`, `shift+up` |
| Scroll down | `scroll_down`, `scrollDown`, `tui.editor.scrollDown` | `ctrl+down`, `shift+down` |
| Page up | `page_up`, `pageUp`, `tui.altScreen.pageUp`, `tui.editor.pageUp` | `pageup`, `ctrl+pageup` |
| Page down | `page_down`, `pageDown`, `tui.altScreen.pageDown`, `tui.editor.pageDown` | `pagedown`, `ctrl+pagedown` |
| Previous prompt | `history_previous`, `historyPrevious`, `tui.editor.historyPrevious` | Unbound |
| Next prompt | `history_next`, `historyNext`, `tui.editor.historyNext` | Unbound |
| Previous item | `select_up`, `selectUp`, `tui.select.up` | `up` |
| Next item | `select_down`, `selectDown`, `tui.select.down` | `down` |
| Previous page of items | `select_page_up`, `selectPageUp`, `tui.select.pageUp` | `pageup` |
| Next page of items | `select_page_down`, `selectPageDown`, `tui.select.pageDown` | `pagedown` |
| Confirm selection | `select_confirm`, `selectConfirm`, `tui.select.confirm` | `enter` |
| Cancel selection | `select_cancel`, `selectCancel`, `tui.select.cancel` | `escape`, `ctrl+c` |

## Settings (`settings.json`)

`SettingsManager` (`packages/coding-agent/src/core/settings/{lib,defaults,diagnostics,parser,persistence}.blood`) loads global settings from `~/.bloodypi/agent/settings.json`, strips leading UTF-8 BOMs (`parser.strip_bom`), runs runtime `pi_schema` validation in `diagnostics.blood` alongside typed decoders for unknown keys or out-of-range values, and merges `<cwd>/.bloodypi/settings.json` only when the project is trusted. `steeringMode` and `followUpMode` map directly to `pi_agent.loop.DeliveryMode` (`OneAtATime` or `All`).

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `defaultProvider` | string | unset | Default provider name. |
| `defaultModel` | string | unset | Default model ID or pattern. |
| `defaultThinkingLevel` | string | `"off"` | Default thinking level (`off` through `max`). |
| `theme` | string | `"dark"` | Initial theme name. |
| `quietStartup` | boolean | `false` | Hide the startup banner when history is empty. |
| `hideThinkingBlock` | boolean | `false` | Hide thinking blocks by default. |
| `showImages` / `terminal.showImages` | boolean | `true` | Render inline images when the terminal supports them. |
| `blockImages` / `images.blockImages` | boolean | `false` | Block image attachments from being sent to models. |
| `autoCompact` / `compaction.enabled` | boolean | `true` | Automatically compact context near the window limit. |
| `compaction.reserveTokens` | integer | `16384` | Tokens reserved for compaction headroom. |
| `compaction.keepRecentTokens` | integer | `20000` | Recent conversation tokens preserved during compaction. |
| `codemode.mode` | string | `"on"` | Codemode tool mode: `"off"`, `"on"`, or `"only"` (`bloodmode` alias also accepted). |
| `codemode.inlineBudget` | integer | `0` | Inline byte budget for codemode responses. |
| `defaultProjectTrust` | string | `"ask"` | Default trust policy for untrusted projects (`"ask"`, `"trust"`, or `"untrust"`). |
| `tuiMode` | string | `"fullscreen"` | Interactive terminal layout (`"fullscreen"` or `"regular"`). |
| `treeFilterMode` | string | `"default"` | Default `/tree` filter (`"default"`, `"no-tools"`, `"user-only"`, `"labeled-only"`, or `"all"`). |
| `steeringMode` | string | `"one-at-a-time"` | Steering queue behavior (`"one-at-a-time"` or `"all"`). |
| `followUpMode` | string | `"one-at-a-time"` | Follow-up queue behavior (`"one-at-a-time"` or `"all"`). |
| `doubleEscapeAction` | string | `"tree"` | Action on double-Escape (`"tree"`, `"fork"`, or `"none"`). |
| `transport` | string | `"auto"` | Streaming transport preference (`"auto"`, `"sse"`, or `"websocket"`). |
| `retry.enabled` | boolean | `true` | Enable automatic retry on transient provider failures. |
| `retry.maxRetries` | integer | `3` | Maximum retry attempts (`0` to `20`). |
| `retry.baseDelayMs` | integer | `2000` | Initial retry backoff delay in milliseconds. |
| `retry.maxDelayMs` | integer | `60000` | Maximum retry backoff delay in milliseconds. |
| `editorPaddingX` | integer | `0` | Horizontal padding inside the editor (`0` to `64`). |
| `autocompleteMaxVisible` | integer | `5` | Maximum visible autocomplete suggestions (`1` to `50`). |
| `shellPath` | string | unset | Custom shell executable path for the `bash` tool. |
| `shellCommandPrefix` | string | unset | Command prefix prepended to `bash` tool invocations. |
| `externalEditor` | string | unset | Override external editor command for `Ctrl+G`. |
| `sessionDir` | string | unset | Override session storage directory. |
| `defaultTools` | string[] | unset | Omit for standard built-ins. An empty array selects none. A trusted project with `["+grep"]` on top of global `[]` enables only `grep` and leaves automatic tool search off. Reload enables additions and keeps currently active tools. CLI filters still apply. |
| `enabledModels` | string[] | `[]` | Ordered model patterns for `Ctrl+P` and RPC `cycle_model`. The CLI `--models` option takes precedence. |
| `packages` | string[] | `[]` | Installed package sources managed by `install` and `remove`. |

## Config schema validation and generation

`packages/coding-agent/src/core/schemas/` defines the five config schemas (`keybindings.blood`, `mcp.blood`, `models.blood`, `settings.blood`, `theme.blood`) using shared builders (`fields.blood`), shared model schemas from `packages/ai/src/providers/model_schema.blood` (`pi_ai.model_schema`, consumed by `models.blood`, `settings.blood`, and `references.blood`), and `pi_schema` (`$ref` via `ref_schema`, `$defs` via `with_defs`, `patternProperties` via `obj_schema_with_patterns`, and factoring via `add_definitions`). `lib.blood` exports `ConfigSchemaKind`, `render_schema_document`, `write_all_schemas`, `check_schemas_dir`, and `validate_config_json`. `references.blood` renders and drift-checks [docs/models-configuration.md](models-configuration.md).

- Validate a JSON file against a schema with `bloodypi schemas validate <settings|keybindings|mcp|models|theme> <file>`.
- Regenerate or drift-check `packages/coding-agent/schemas/*.schema.json` with `packages/coding-agent/scripts/generate-schemas.sh [--check]`.
- Regenerate or drift-check `docs/models-configuration.md` with `packages/coding-agent/scripts/generate-references.sh [--check]` (or `bloodypi schemas references [--out <path>] [--check]`).
- `packages/coding-agent/scripts/test/schemas_tests.blood` fails if any committed schema file or `docs/models-configuration.md` drifts from Blood source.

### Runtime schema validation (Phase 0 Experiment 3)

`core/settings/diagnostics.blood`, `core/keybindings.blood`, and `extensions/mcp/config.blood` run a hybrid path that pairs `pi_schema` validation with typed Blood decoders. In release `-O3` benchmarks (N=500, warm=20), direct `validate_config_json` took 23, 47, and 36 µs, prebuilt `pi_schema` took 3, 1, and 16 µs, and typed decoders took 1, 1, and 1 µs for `settings.json`, `keybindings.json`, and `mcp.json`. Running both keeps zero schema drift while preserving domain-specific diagnostics at about 106 µs uncached or 20 µs prebuilt across all three files.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `BLOODYPI_AGENT_DIR` | Override `~/.bloodypi/agent` for settings, auth, themes, MCP, and trust files (`BLOODYPI_CODING_AGENT_DIR` also supported). |
| `BLOODYPI_SESSION_DIR` | Override the default session storage directory (`$BLOODYPI_AGENT_DIR/sessions`; `BLOODYPI_CODING_AGENT_SESSION_DIR` also supported). |
| `PI_CODEMODE_MAX_WORKERS` | Maximum concurrent Lua 5.1 codemode workers in the process-wide FIFO `WorkerPool` (default `2`; `BLOODYPI_CODEMODE_MAX_WORKERS` fallback). |
| `PI_TIMING` | Set to `1` to emit `Startup Timings` per-phase millisecond deltas from `packages/coding-agent/src/core/timings.blood`. |
| `HOME` | Fallback base directory for `~/.bloodypi/agent` and `~` path expansion. |
| `XDG_CONFIG_HOME` | Base directory for `omarchy/current/theme/colors.toml` and `omarchy/themes/`. |
| `VISUAL`, `EDITOR` | External editor binary for `Ctrl+G` (falls back to `vi`). |
| `TMPDIR` | Directory for temporary files such as `/share` HTML exports, spill files, and `Ctrl+G` drafts (falls back to `/tmp`). |
| `WAYLAND_DISPLAY` | Selects `wl-copy` and `wl-paste` over `xclip` and `xsel`. |
| `PI_IMAGE_PROTOCOL`, `PI_TRUE_COLOR`, `PI_HYPERLINKS` | Override terminal image detection (`kitty`, `iterm2` or `none`), true color or hyperlinks (`1` or `0`). |
| `TERM`, `COLORTERM`, `TERM_PROGRAM`, `KITTY_WINDOW_ID`, `WT_SESSION`, `ITERM_SESSION_ID`, `WEZTERM_PANE`, `TMUX` | Terminal capability and inline image protocol detection. |
