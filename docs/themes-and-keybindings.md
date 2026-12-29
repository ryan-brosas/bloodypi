# Themes, keybindings, and settings

Customize `bloodypi` appearance, shortcuts, runtime defaults, and environment variables through JSON files and Omarchy desktop themes.

## Built-in OkHSL palettes

`bloodypi` ships with two built-in themes, `dark` (default) and `light`, defined in `packages/tui/src/theme.blood` using perceptual OkHSL color values converted to 24-bit RGB. Both palettes populate tokens for core chrome, message blocks, tool status backgrounds, markdown elements, word-level diffs, syntax highlighting, thinking-level borders, bash mode, and HTML export.

## Custom JSON themes

Place custom theme files at:

- Project scope: `<cwd>/.bloodypi/themes/<name>.json`
- User scope: `~/.bloodypi/agent/themes/<name>.json`

You can also pass `--theme <path>` on the CLI. Project themes take precedence over user themes with the same name.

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

Customize global TUI shortcuts in `~/.bloodypi/agent/keybindings.json`. Values accept a single key string or an array of key strings (the first entry is used), and both short names and dotted names are accepted:

| Action | Keys accepted in JSON | Default |
| --- | --- | --- |
| Submit input | `submit`, `tui.input.submit` | `enter` |
| Insert newline | `newline`, `newLine`, `tui.input.newLine` | `shift+enter` |
| Abort / close overlay | `abort`, `interrupt`, `app.interrupt` | `escape` |
| Toggle thinking blocks | `toggle_thinking`, `toggleThinking`, `app.thinking.toggle` | `ctrl+t` |
| Toggle tool outputs | `toggle_tools`, `expandTools`, `app.tools.expand` | `ctrl+o` |
| Open model picker | `model_picker`, `selectModel`, `app.model.select` | `ctrl+l` |
| Open external editor | `external_editor`, `externalEditor`, `app.editor.external` | `ctrl+g` |
| Copy last assistant message | `copy_last`, `copyLast`, `app.message.copy` | `ctrl+x` |
| Exit when editor is empty | `quit`, `exit`, `app.exit` | `ctrl+d` |

Run `/reload` in the TUI to reload `keybindings.json` and themes without restarting.

## Settings (`settings.json`)

`bloodypi` loads global settings from `~/.bloodypi/agent/settings.json` and, when the project is trusted, merges project-local overrides from `<cwd>/.bloodypi/settings.json`.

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
| `steeringMode` | string | `"one-at-a-time"` | Steering queue behavior (`"one-at-a-time"` or `"all"`). |
| `followUpMode` | string | `"one-at-a-time"` | Follow-up queue behavior (`"one-at-a-time"` or `"all"`). |
| `doubleEscapeAction` | string | `"tree"` | Action on double-Escape. |
| `editorPaddingX` | integer | `0` | Horizontal padding inside the editor. |
| `enabledModels` | string[] | `[]` | Scoped model patterns for `Ctrl+P` cycling. |
| `packages` | string[] | `[]` | Installed package sources managed by `install` and `remove`. |

## Environment variables

| Variable | Purpose |
| --- | --- |
| `BLOODYPI_AGENT_DIR` | Override `~/.bloodypi/agent` for settings, auth, themes, MCP, and trust files (`BLOODYPI_CODING_AGENT_DIR` also supported). |
| `BLOODYPI_SESSION_DIR` | Override the default session storage directory (`$BLOODYPI_AGENT_DIR/sessions`; `BLOODYPI_CODING_AGENT_SESSION_DIR` also supported). |
| `HOME` | Fallback base directory for `~/.bloodypi/agent` and `~` path expansion. |
| `XDG_CONFIG_HOME` | Base directory for `omarchy/current/theme/colors.toml` and `omarchy/themes/`. |
| `VISUAL`, `EDITOR` | External editor binary for `Ctrl+G` (falls back to `vi`). |
| `TMPDIR` | Directory for temporary files such as `/share` HTML exports and `Ctrl+G` drafts (falls back to `/tmp`). |
| `WAYLAND_DISPLAY` | Selects `wl-copy` and `wl-paste` over `xclip` and `xsel`. |
| `TERM`, `COLORTERM`, `TERM_PROGRAM`, `KITTY_WINDOW_ID`, `WT_SESSION`, `ITERM_SESSION_ID`, `WEZTERM_PANE`, `TMUX` | Terminal capability and inline image protocol detection. |
