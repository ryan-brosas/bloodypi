# BloodyPi Verification Pitfalls

| Area | Failure Mode | Root Cause | Required Fix / Check |
| :--- | :--- | :--- | :--- |
| Build & Temp | `/tmp` quota exceeded (`errno 122` / LLVM link exit 135) | Default `/tmp` fills up during LLVM/Blood incremental builds and linking | Always export `TMPDIR=/var/tmp` and pass `--db $(mktemp -d /var/tmp/blood-XXXX)` |
| Models & Auth | `OPENAI_API_KEY` unlocks `openai-codex` or `models-store.json` fails to load | Flat/un-keyed schema assumptions or overly broad env-key matching in `--list-models` | Verify `models-store.json` is provider-keyed and `--list-models` strictly gates providers by their own auth |
| TUI Overlays | `ModelPicker` / overlay text appears corrupted in test assertions | Naive ANSI strippers ignore CSI ECH (`\x1b[NX`) erase-character sequences | Test interactive TUI in a real PTY with full terminal emulation (e.g. `pyte`) |
| TUI Scrolling | Scroll locks or scrollbar thumb misplaces on wrapped text / collapsed `read`/`edit`/`bash` cards; resize breaks pin; scrollbar drag fails | `VList` height underestimation, stale `viewport_rows` on resize, or missing `MOUSE_PRESS`/`DRAG`/`RELEASE` routing | Verify wrapped & collapsed card heights, `viewport_rows` re-pinning on resize, and scrollbar mouse press/drag/release events in PTY |
| TUI Duplication | Duplicate `!cmd` `BashExecution` cards or duplicate `.UserMessage` echo | Both `submit_editor` and `main.blood` / `AgentEvent.MessageStart` emit the same item | Verify single card per `!cmd` and `pending_user_echo` deduplication on `.UserMessage` |
| Keybindings | `Ctrl+Y` triggers `copy_last` instead of Emacs kill-ring yank | Keybinding collision in input handler | Rebind `copy_last` to `ctrl+x` so `Ctrl+Y` performs kill-ring yank |
| `/3d` Rendering | Missing or broken truecolor output in `/3d` view | `render.blood` (`draw_ansi_line`) mishandles ANSI SGR truecolor sequences | Verify SGR `38;2;R;G;B` / `48;2;R;G;B` parsing in `draw_ansi_line` |
| Blood `0.0.26` | Compile/type errors in new tests or helpers | Using `let mut`, `::` paths, `if let`, `needs` on `test` blocks, or invalid `fork` captures | Use immutable `let` / `mut` params, `.` paths, `if x is .Some(v)`, no `needs` on `test` blocks, and valid `fork` captures |
