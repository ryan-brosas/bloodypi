# pi_tui

Interactive terminal UI state, rendering, keyboard input, theming, markdown, diff, Mermaid, LaTeX, and terminal image support.

## Purpose and layer

`pi_tui` sits in the terminal UI layer of the 15-package workspace (`workspace.blood`). It depends on `pi_ai` and `pi_agent` (never `pi_coding_agent`) and is consumed by `pi_coding_agent`.

## Dependencies and capability grants

`packages/tui/package.blood` declares two workspace dependencies and eight external/stdlib dependencies:

- `pi_ai` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `pi_agent` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`)
- `tui` (`source: .Blood`, `caps: [.Env]`, `allow_ffi: true`)
- `ui.tokens` (`source: .Git`)
- `terminal` (`source: .Blood`, `caps: [.Env]`, `allow_ffi: true`)
- `ansi` (`source: .Blood`)
- `md` (`source: .Blood`)
- `syntax` (`source: .Blood`)
- `fuzzy` (`source: .Blood`)
- `diff` (`source: .Blood`, `allow_ffi: true`, `allow_callbacks: [...]`)

Functions in `src/*.blood` declare the following `needs` capabilities:

- `std.os.ExitCleanup`
- `std.os.Libc`
- `std.sys.Clock`
- `std.sys.Env`
- `std.sys.Fs`
- `std.tasks.Tasks`
- `terminal.HostSys`
- `terminal.TermWakeCtlSys`
- `terminal.TermWakeSys`

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/state.blood`: UI state and projection types `OverlayKind`, `TreeFilterMode`, `EasterEggKind`, `PastedChunk`, `ForkEntry`, `DisplayBlockKind`, `DisplayBlock`, `FooterInfo`, `SlashCommandItem`, `ModelItem`, `TreeNodeItem`, `UiCommand`, `ThemeTokens`, `KeyBindings`, `SessionInfoSummary`, `TuiState`, `builtin_theme`, and `builtin_slash_commands`.
- `src/runtime.blood`: Event loop and dispatch `Msg`, `handle_ui_msg`, `handle_msg`, `handle_terminal_event_with_raw`, `handle_terminal_event`, and `run_interactive`.
- `src/render.blood`: Layout and overlay drawing `UiMsg` and `draw`.
- `src/input.blood`: Keyboard and slash command handling `cycle_thinking_level`, `execute_slash_command`, `preview_selected_theme`, `handle_paste_text`, `handle_key_event`, and `handle_key_event_with_raw`.
- `src/theme.blood`: Palette mapping and JSON/Omarchy loading `UiPalette`, `dark_palette`, `light_palette`, `from_tokens`, `from_omarchy_tokens`, `load_theme_json`, `load_custom_theme`, `to_tui_theme`, and `tone_style`.
- `src/oklab.blood`: Color conversion `linear_srgb_to_rgb`, `okhsl_to_rgb`, and `parse_okhsl`.
- `src/markdown.blood`: Markdown rendering `StyledSpan`, `StyledLine`, `render_inline_markdown`, `render_markdown`, and `plain_lines`.
- `src/diff.blood`: Diff highlighting `LineKind`, `DiffSpan`, `DiffLine`, `DiffStats`, `RenderedDiff`, `parse_and_highlight_diff`, `diff_stats`, and `format_stats`.
- `src/mermaid.blood`: Diagram rendering `Role`, `MermaidSpan`, `MermaidLine`, `MermaidDiagram`, `FlowDir`, `NodeShape`, `EdgeKind`, `style_for_role`, and `render_mermaid`.
- `src/latex.blood`: Math conversion `render_latex`, `render_latex_display`, `convert_inline_latex`, and `convert_display_latex`.
- `src/terminal_image.blood`: Image encoding `ImageProtocol`, `TerminalCapabilities`, `detect_capabilities`, `encode_kitty`, `encode_iterm2`, `format_image_fallback`, and `render_image`.
- `src/logo.blood`: Logo and hints `KeyHint`, `pi_logo_lines`, `supports_pi_logo`, `pi_wordmark`, `spinner_frames`, `spinner_frame`, `startup_keybinding_hints`, and `startup_hints_line`.
- `src/kill_ring.blood`: Cut/copy buffer `KillRing`.
- `src/undo_stack.blood`: Bounded undo history `UndoSnapshot` and `UndoStack`.
- `src/word_nav.blood`: Word navigation and kill helpers `EditResult`, `move_word_left`, `move_word_right`, `delete_word_backward`, `delete_word_forward`, `kill_to_line_end`, and `kill_to_line_start`.
- `src/easter_eggs.blood`: Visual easter eggs `Rgb`, `is_armin_pixel`, `armin_lines`, `render_3d_pi_frame`, `radius_features`, and `render_radius_frame`.
- `src/tui_tests.blood`, `src/editor_tests.blood`, and `src/rich_tests.blood`: Unit and widget tests.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/tui/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_tui
```
