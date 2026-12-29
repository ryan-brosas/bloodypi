# pi_coding_agent

CLI binary (`pi_coding_agent.main`), built-in coding tools, session persistence, HTML export, print and JSON-RPC modes, and Linux/Omarchy integration.

## Purpose and layer

`pi_coding_agent` sits in the application layer of the 12-package workspace (`workspace.blood`). It integrates `pi_schema`, `pi_telemetry`, `pi_env`, `pi_ai`, `pi_mcp`, `pi_agent`, and `pi_tui` into the `bloodypi` executable.

## Dependencies and capability grants

`packages/coding-agent/package.blood` sets `entry: "pi_coding_agent.main"`, enables `ffi: Ffi {}`, and declares 15 dependencies:

- Workspace packages: `pi_schema`, `pi_telemetry`, `pi_env` (`caps: [.Env, .Fs]`, `allow_ffi: true`), `pi_ai` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler]`), `pi_mcp` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`), `pi_agent` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]`), and `pi_tui` (`caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio, .Tty]`, `allow_ffi: true`).
- Stdlib packages: `fuzzy`, `yaml`, `regex`, `walk` (`caps: [.Env, .Fs]`, `allow_ffi: true`), `diff` (`allow_ffi: true`, `allow_callbacks: [...]`), `html`, `http` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`), and `terminal` (`caps: [.Env]`, `allow_ffi: true`).

Functions in `src/*.blood` declare the following `needs` capabilities:

- `http.Client`
- `pi_telemetry.memory.Telemetry`
- `std.os.ExitCleanup`
- `std.os.Libc`
- `std.sys.Clock`
- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Net`
- `std.sys.Poll`
- `std.sys.Process`
- `std.sys.Random`
- `std.sys.Stdio`
- `std.tasks.Tasks`
- `terminal.HostSys`
- `terminal.TermWakeCtlSys`
- `terminal.TermWakeSys`

## Source files and exports

- `src/lib.blood` and `src/main.blood`: Package root (`ready`, `version`) and CLI entry point (`discover_themes`, `main`).
- `src/args.blood`: Argument parser `CliMode`, `Subcommand`, `ArgError`, `CliArgs`, `parse_args`, `emit_warnings`, `version_text`, and `help_text`.
- `src/subcommands.blood`: Subcommand handlers `run_auth`, `run_mcp`, `run_list`, `run_list_models`, `run_install`, `run_remove`, `run_update`, `run_config`, and `run_doctor`.
- `src/session.blood` and `src/session_ops.blood`: Session tree persistence and ops (`SessionHeader`, `SessionEntryKind`, `SessionEntry`, `SessionContext`, `SessionInfoSummary`, `SessionManager`, `clone_session`, `import_session`, `export_session_auto`, `share_session_gist`, `collect_bug_report`).
- `src/session_runner.blood`: Active session driver `AgentConfig` and `AgentSession`.
- `src/print_mode.blood` and `src/rpc_mode.blood`: Non-interactive and JSON-RPC modes (`run_text`, `run_json`, `LfLineReader`, `RpcState`, `handle_rpc_line`, `run_rpc_loop`).
- `src/export_html.blood`: HTML exporter `default_output_path`, `render_session_html_with_theme`, `render_session_html`, and `export_session_file`.
- `src/compaction.blood`: Context compaction `Config`, `estimate_tokens`, `find_compaction_cut_point`, `should_compact`, and `compact_session`.
- `src/settings.blood`, `src/trust.blood`, `src/keybindings.blood`, `src/model_defaults.blood`, `src/virtual_models.blood`, `src/usage_totals.blood`: Configuration, project trust (`save_project_trust`), keybindings (`KeyBindingsConfig`), model defaults (`pick_default_model`), virtual models (`VirtualModel`, `resolve_virtual_model`), and usage totals (`SessionUsageTotals`, `compute_session_stats`).
- `src/resources.blood`: Theme, context file, skill, and prompt template discovery (`ContextFile`, `Skill`, `PromptTemplate`, `SystemPromptOptions`, `build_system_prompt`).
- `src/package_manager.blood`, `src/doctor.blood`, `src/crash_log.blood`, `src/output_guard.blood`, `src/linux.blood`: Package manager (`install_package`, `remove_package`, `list_packages`, `update_packages`), diagnostics (`DoctorReport`, `run_doctor`), crash log (`CrashRecord`, `append_crash`), output sanitizer (`sanitize_output`), and Linux helpers (`OmarchyPalette`, `resolve_cwd`, `copy_to_clipboard`, `paste_from_clipboard`, `open_in_external_editor`, `load_omarchy_theme`).
- `src/tools/`: Built-in tools (`read.blood`, `edit.blood`, `write.blood`, `bash.blood`, `grep.blood`, `find.blood`, `ls.blood`, `registry.blood` with `ToolRegistry`, `truncate.blood` with `TruncationResult`, `path_utils.blood`, `lib.blood`, and `tools_tests.blood`).
- `src/*_tests.blood`: Unit and CLI test suites (`adopt_tests.blood`, `agent_tests.blood`, `cli_tests.blood`, `core_tests.blood`, `linux_tests.blood`, `parity_tests.blood`).

## Check, test, and build

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/coding-agent/src/main.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_coding_agent
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) build pi_coding_agent.main --release -o ./bloodypi
```
