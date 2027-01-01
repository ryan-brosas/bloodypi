# pi_tui

Interactive terminal UI state, rendering, keyboard input, theming, markdown, diff, Mermaid, LaTeX, and terminal image support.

## Purpose and layer

`pi_tui` sits in the terminal UI layer of the 15-package workspace (`workspace.blood`). It depends on `pi_ai` and `pi_agent` (never `pi_coding_agent`) and is consumed by `pi_coding_agent`.

## Dependencies and capability grants

`packages/tui/package.blood` declares two workspace dependencies and nine external or standard library dependencies.

- `pi_ai` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `pi_agent` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`)
- `tui` (`source: .Blood`, `caps: [.Env]`, `allow_ffi: true`)
- `ui.tokens` (`source: .Git`)
- `terminal` (`source: .Blood`, `caps: [.Env]`, `allow_ffi: true`)
- `ansi` (`source: .Blood`)
- `md` (`source: .Blood`)
- `image` (`source: .Blood`)
- `syntax` (`source: .Blood`)
- `fuzzy` (`source: .Blood`)
- `diff` (`source: .Blood`, `allow_ffi: true`, `allow_callbacks: [...]`)

Functions under `src/` declare the following `needs` capabilities:

- `std.os.ExitCleanup`
- `std.os.Libc`
- `std.sys.Clock`
- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Stdio`
- `std.tasks.Tasks`
- `terminal.HostSys`
- `terminal.TermWakeCtlSys`
- `terminal.TermWakeSys`

Tool cards show the measured duration when `DisplayBlockKind.ToolCall.duration_ms` is present. Skipped and rejected calls show their error without a fabricated time. Session replay matches results to calls by ID.

## Source map

Follow [Pi’s TUI package](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/tui/src) for the runtime and component split. Blood file names use underscores. The public namespaces stay stable across files. Keep the actor, settings loader and workspace file discovery in the coding agent.

| Pi area | Native files under `src/` | Entry points and responsibilities |
| --- | --- | --- |
| `index.ts`, `tui.ts` | `lib.blood`, `tui.blood`, `state.blood`, `components/overlay.blood` | `TuiState`, `UiCommand`, `Msg`, `run_interactive`, `UiSync`, `OverlayOptions`, `compute_overlay_rect`, and `OverlayStack` |
| `tui-alt-screen.ts`, `tui-main-screen.ts`, `layout.ts`, `layout-node.ts` | `tui_alt_screen.blood`, `tui_main_screen.blood`, `layout.blood`, `layout_node.blood`, `alt_screen_search.blood` | `draw`, `MainScreenRenderer`, scrollback row counts, search, tail following, `LayoutRect`, and `SizeSpec` |
| `terminal.ts`, `stdin-buffer.ts`, `wheel-scroll.ts` | `terminal.blood`, `stdin_buffer.blood`, `wheel_scroll.blood` | `handle_terminal_event_with_raw`, `StdinBuffer`, mouse routing, and `WheelScrollAccelerator` |
| `terminal-colors.ts`, `program-status.ts`, `program-resume.ts`, `utils.ts` | `terminal_colors.blood`, `program_status.blood`, `program_resume.blood`, `utils.blood` | OSC 10/11/12/4 & CSI 997 color codecs, OSC 7501/9;4 status & keepalive, OSC 7577 resume, ANSI width/truncation/wrapping |
| `keys.ts`, `keybindings.ts` | `keys.blood`, `keybindings.blood`, `components/input.blood` | `Chord`, `KeyBindings` and `handle_key_event_with_raw` |
| `components/editor.ts` | `components/{editor,paste}.blood`, `paste_markers.blood`, `editor_history.blood`, `word_{navigation,segmenter,trie}.blood`, `undo_stack.blood`, `kill_ring.blood` | `replace_draft`, `handle_paste_text`, `TuiState.expand_pasted_chunks`, prompt history, `UndoStack` and `KillRing` |
| `autocomplete.ts`, `components/select-list.ts`, `components/settings-list.ts` | `autocomplete.blood`, `commands.blood`, `components/{autocomplete,select_list,settings_list,overlays}.blood` | `TuiState.refresh_arguments`, candidate ranking, picker navigation, `SettingsListState`, preview, and `execute_slash_command` |
| `components/{box,spacer,stack,v-stack,h-stack,scroll-view,truncated-text,loader,mouse-region}.ts` | `components/{box,spacer,stack,v_stack,h_stack,scroll_view,truncated_text,loader,mouse_region}.blood` | Composable layout stacks, bordered boxes, spacers, truncated text, loaders, mouse hit-testing, and scroll view with OSC 133 jumps |
| `colors.ts`, `oklab.ts` | `colors.blood`, `oklab.blood` | `UiPalette`, `load_theme_json`, Omarchy and OkHSL conversion |
| `components/text.ts`, `components/markdown.ts`, `latex.ts` | `components/{text,markdown,diff,mermaid,tool_cards}.blood`, `latex.blood` | Styled text, markdown, diffs, diagrams, tool output and math |
| `terminal-image.ts`, `components/image.ts` | `terminal_image.blood`, `components/{image,kitty}.blood` | `Image.render`, `ImageCache`, Kitty virtual placements, iTerm2 encoding and text fallback |
| Coding-agent components | `components/{logo,easter_eggs}.blood` | Startup hints, spinner and animated overlays |

`KeyBindings` stores ordered lists of keys. Use `["ctrl+l", "alt+m"]` to bind two shortcuts to a single action, or `[]` to disable it. The [settings guide](../../docs/themes-and-keybindings.md#keybindings-keybindingsjson) covers the JSON names. The coding agent shares live queues with the actor. `TuiState.begin_prompt` marks a turn active before the first agent event so additional submissions can steer or queue follow-ups during startup. `UiSync.finish` returns undelivered prompts to the editor.

Use `handle_paste_text` for terminal paste and `replace_draft` for a whole prompt returned by an external editor. Read `TuiState.expand_pasted_chunks` before handing text to another process. Paste IDs follow the active entries in `TuiState.pasted_chunks`, so undo restores the labels and bodies together. The next ID is `pasted_chunks.len() + 1`.

Word navigation uses embedded ICU 76.1 dictionaries for Chinese, Japanese, Thai, Lao, Khmer and Burmese. The Blood segmenter returns byte offsets on grapheme boundaries. ICU versions, normalization and unfamiliar words can change where Pi splits a phrase. To reproduce [the generated data](src/generated/word_dictionaries.blood), run [the generator](scripts/generate-word-dictionaries.py) with an ICU 76.1 data file. The generator checks each dictionary against its pinned digest. Building and running BloodyPi need neither Python nor a system ICU library.

The `UiSync` layer supplies synchronous completions and an image cache to `run_interactive`. Both stay outside the reloadable `TuiState`. After editing, `refresh_arguments` passes the command and the argument text up to the caret to the provider. Navigation reuses those results. The [coding-agent provider](../coding-agent/src/modes/interactive/autocomplete.blood) reads the current model scope, reasoning support, login methods and MCP servers. File suggestions still use the workspace candidate list.

`draw_with_images` prepares visible Kitty images and a small scroll margin. The coding agent applies EXIF orientation when converting JPEG, GIF and WebP to PNG. The cache holds up to 32 conversions, including failed attempts. The terminal loop sends a placement once and moves it with Unicode placeholder cells. Hiding, scrolling away or clearing the history releases only the affected image IDs. Other terminals and undecodable images get a text description.

## Regression tests

`package.blood` keeps runtime files under `src/` and includes `scripts/test/*.blood` in a test-only leaf batch. Keep tests and fixtures in [scripts/test/](scripts/test/). The namespace in a test can match the implementation when it needs internal helpers.

Use [Pi’s test directory](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/tui/test) to compare the corresponding behavior. The table groups related cases by subject. It does not imply complete coverage of each upstream file.

| Pi tests (`*.test.ts`) | Blood tests under `scripts/test/` | Behavior |
| --- | --- | --- |
| `keybindings`, `keys`, `select-list` | `keybindings_tests.blood` | Alternatives, unbinding, action priority, picker navigation and model cycling |
| `autocomplete-skill-slash`, `autocomplete` | `autocomplete_tests.blood` | Argument providers, triggers, selection, path quoting and suffix preservation |
| `editor-history-keybindings`, `editor`, `input` | `editor_history_tests.blood`, `editor_tests.blood`, `paste_tests.blood` | Draft restoration, multiline history, kill ring, paste normalization, marker navigation and undo |
| `word-navigation`, `undo-stack` | `word_navigation_tests.blood`, `undo_stack_tests.blood` | Dictionary boundaries, mixed scripts, paste markers, grouped undo and snapshot limits |
| `tui-render`, `tui-alt-screen`, `wheel-scroll` | `tui_tests.blood`, `wheel_scroll_tests.blood` | Rendering, streamed events, overlays, resizing and wheel gestures |
| `visible-width`, `regression-regional-indicator-width`, `tab-width` | `layout_tests.blood` | ANSI controls, grapheme widths, tab expansion and scrollback rows |
| `terminal-image`, `tui-alt-screen`, `bug-regression-isimageline-startswith-bug` | `terminal_image_tests.blood`, `kitty_display_tests.blood` | Image conversion, cache eviction, packet sizes, resize, redraw, cleanup and fallback |
| `stdin-buffer`, `terminal-colors`, `program-status`, `program-resume`, `wrap-ansi`, `truncate-to-width`, `slice-graphemes` | `terminal_protocols_tests.blood` | Stream framing, bracketed paste, OSC color/status/resume codecs, ANSI width, truncation, slicing, wrapping, and OSC 8 lookup |
| `layout`, `settings-list`, `truncated-text`, `mouse-components`, `tui-render`, `tui-shrink` | `components_layout_tests.blood` | Stack allocation, bordered boxes, spacers, truncated text, loaders, settings list, mouse regions, scroll view, OSC 133 jumps, and main-screen diff rendering |
| `overlay-options`, `overlay-short-content`, `overlay-non-capturing` | `overlay_options_tests.blood` | All 9 anchors, fixed/percent sizing, margins, offsets, short-content compositing, and non-capturing stacks |
| `markdown`, `latex`, `colors` and coding-agent components | `rich_tests.blood`, `logo_tests.blood`, `theme_tests.blood`, `oklab_tests.blood` | Tool cards, markup, hints, themes and color conversion |

The [coding-agent tests](../coding-agent/scripts/test/) exercise providers in `interactive_autocomplete_tests.blood`, replay in `interactive_tests.blood`, orientation in `read_image_tests.blood`, settings reload in `keybindings_tests.blood` and actor queue handling in `interactive_queue_tests.blood`. For a real terminal, build the release binary and run the PTY harness.

```bash
./test.sh blood test packages/tui/scripts/test
./test.sh scripts/test-suite.sh coding-agent
./test.sh scripts/test-suite.test.sh
blood build pi_coding_agent.main --release -o ./bloodypi
./test.sh python3 -B .agents/skills/verify-bloodypi/scripts/verify-pty.py --bin ./bloodypi
```
