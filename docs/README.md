# BloodyPi Docs: start here

BloodyPi is a 12-package Blood `0.0.26` workspace (`workspace.blood`) layered bottom-up: `schema`, `telemetry`, and `env` provide foundational contracts; `ai` and `mcp` handle LLM wire protocols and MCP tool servers; `agent` drives the tool-calling loop; `tui` renders the terminal interface; `bloodmode`, `durable`, and `chord` provide sandboxed execution, durable state, and cross-process object hosting; `coding-agent` (`pi_coding_agent.main`) delivers the CLI, built-in tools, session persistence, HTML export, and RPC mode; and `evals` hosts evaluation suites. Every package declares explicit `needs` capabilities and compiles to a single native binary with no JS runtime.

Read only your task's row in order and in full. **Never read whole:** `upstream-pi/` bulk sources, `docs/benchmarks.md` raw logs, or full test files unrelated to your change.
**Core:** this README, [process.md](process.md), [slices.md](slices.md) (less the task's skips); about 5k tokens (bytes / 3.5).
**Verification:** [verify-bloodypi](../.agents/skills/verify-bloodypi/SKILL.md) covers build, test, lint, PTY/TUI, models/auth, and RPC checks.

## User guides

- [CLI and interactive TUI](cli-and-tui.md): Flags, subcommands, print/json/rpc modes, slash commands, editor shortcuts, scrolling, overlays, and easter eggs.
- [Providers and models](providers-and-models.md): API keys, all 10 OAuth providers, `models-store.json` refresh, auth-only `--list-models`, `models.json`, virtual models, and flagship defaults.
- [Themes and keybindings](themes-and-keybindings.md): OkHSL `dark` and `light` palettes, custom JSON themes, Omarchy `colors.toml` sync, `/theme` live preview, `keybindings.json`, and `settings.json`.
- [Sessions and RPC](sessions-and-rpc.md): JSONL v3 sessions, `/tree` navigation, branching, compaction, HTML export, `--mode json`, and `--mode rpc`.
- [Packages, MCP, and bloodmode](packages-mcp-codemode.md): Package manager (`install`, `remove`, `list`, `update`), skills, prompt templates, MCP servers, `bloodmode` Lua sandbox, CAS mesh, SQLite index, project trust, and containerization.
- [Background jobs](packages-jobs.md): Native `pi_jobs` runner, 1 MiB stream spooler, built-in `jobs` tool, and `bloodypi jobs` CLI.
- [Repository cartography](packages-repomap.md): Native `pi_repomap` extractor, heat-diffusion `substrate`, built-in `map` tool, and `bloodypi map` CLI.
- [Structural review](packages-review.md): Native `pi_review` structural analysis, policy gating, built-in `review` tool, and `bloodypi review` CLI.

## Package READMEs

- [packages/schema/README.md](../packages/schema/README.md) (`pi_schema`)
- [packages/telemetry/README.md](../packages/telemetry/README.md) (`pi_telemetry`)
- [packages/env/README.md](../packages/env/README.md) (`pi_env`)
- [packages/ai/README.md](../packages/ai/README.md) (`pi_ai`)
- [packages/mcp/README.md](../packages/mcp/README.md) (`pi_mcp`)
- [packages/agent/README.md](../packages/agent/README.md) (`pi_agent`)
- [packages/tui/README.md](../packages/tui/README.md) (`pi_tui`)
- [packages/bloodmode/README.md](../packages/bloodmode/README.md) (`pi_bloodmode`)
- [packages/jobs/README.md](../packages/jobs/README.md) (`pi_jobs`)
- [packages/repomap/README.md](../packages/repomap/README.md) (`pi_repomap`)
- [packages/review/README.md](../packages/review/README.md) (`pi_review`)
- [packages/durable/README.md](../packages/durable/README.md) (`pi_durable`)
- [packages/chord/README.md](../packages/chord/README.md) (`pi_chord`)
- [packages/coding-agent/README.md](../packages/coding-agent/README.md) (`pi_coding_agent`)
- [packages/evals/README.md](../packages/evals/README.md) (`pi_evals`)

## Tasks

### `ai` (`packages/ai` — `pi_ai`)
- **Docs:** core plus [slices.md](slices.md) (`pi_ai` row); about 5k tokens.
- **Recipes:** "I want to add or update an LLM wire protocol (including Bedrock Converse + SigV4)", "I want to parse SSE chunks into `Message`", "I want to configure thinking budgets, usage costs, or the model catalog", "I want to add OAuth PKCE/device-code auth (10 providers) or image (`openrouter-chat-images`) / classifier (`system-one`) APIs".
- **Reference code:** `packages/ai/src/client.blood` (`stream_cancellable`, `stream`), `packages/ai/src/catalog_generated.blood` (`catalog_models`), `packages/ai/src/anthropic.blood` (`build_request`, `Decoder`), `packages/ai/src/openai_responses.blood` (`build_request`, `Decoder`), `packages/ai/src/bedrock.blood` (AWS SigV4 signer, Converse request builder & decoder), `packages/ai/src/pi_messages.blood`, `packages/ai/src/google_interactions.blood`, `packages/ai/src/mistral.blood`, `packages/ai/src/images.blood` (`generate_images`, `openrouter-chat-images`), `packages/ai/src/classifiers.blood` (`classify`, `cloudflare-workers-ai-system-one`, `typesafe-system-one`), `packages/ai/src/oauth.blood` (`all_oauth_providers`, `generate_pkce`, `start_device_code`, `await_oauth_callback`, `refresh_oauth_token`), `packages/ai/src/auth.blood`, `packages/ai/src/transform_messages.blood` (`pi_ai.transform_messages`, `transform_for_model`), `packages/ai/src/lib.blood` (`thinking_budget_for_level`, `compute_usage_cost`). **Don't copy:** raw `String` secrets—always wrap credentials in `std.Redacted`.
- **Skip:** `packages/tui`, `packages/coding-agent`, `packages/chord`, `packages/durable`, `packages/evals`, `docs/benchmarks.md`.

### `tools` (`packages/coding-agent` — `pi_coding_agent.tools.*`)
- **Docs:** core plus [AGENTS.md](../AGENTS.md) (Blood invariants); about 6k tokens.
- **Recipes:** "I want to add a built-in coding tool", "I want to register a tool in the tool registry", "I want to truncate large tool output safely".
- **Reference code:** `packages/coding-agent/src/tools/` (`read.blood`, `edit.blood`, `write.blood`, `bash.blood`, `grep.blood`, `find.blood`, `ls.blood`, `registry.blood`, `truncate.blood`, `path_utils.blood`). **Don't copy:** reading `$PWD` directly for relative paths—resolve via `getcwd()`.
- **Skip:** `packages/ai` wire decoders, `packages/tui`, `packages/chord`, `packages/durable`, `packages/evals`.

### `tui` (`packages/tui` — `pi_tui`)
- **Docs:** core plus [AGENTS.md](../AGENTS.md) (Blood invariants); about 6k tokens.
- **Recipes:** "I want to add an overlay or slash command", "I want to map theme tokens to terminal styles", "I want to handle `AgentEvent` updates in the UI actor loop".
- **Reference code:** `packages/tui/src/state.blood` (`TuiState`, `OverlayKind` including `LoginPicker`/`LogoutPicker`/`SettingsMenu`/`ThemePicker`/`ThinkingPicker`/`ForkPicker`/`ScopedModelsPicker`/`TrustPicker`, `DisplayBlockKind`, `UiCommand`, `builtin_slash_commands`), `packages/tui/src/runtime.blood` (`run_interactive`, `handle_msg`, `handle_terminal_event`), `packages/tui/src/theme.blood` (`UiPalette`, `to_tui_theme`), `packages/tui/src/render.blood`, `packages/tui/src/input.blood` (`execute_slash_command`), `packages/tui/src/oklab.blood`, `packages/tui/src/logo.blood`, `packages/tui/src/latex.blood`, `packages/tui/src/mermaid.blood`, `packages/tui/src/diff.blood`, `packages/tui/src/markdown.blood`, `packages/tui/src/terminal_image.blood`, `packages/tui/src/kill_ring.blood`, `packages/tui/src/undo_stack.blood`, `packages/tui/src/word_nav.blood`, `packages/tui/src/easter_eggs.blood`. **Don't copy:** upward imports from `pi_coding_agent` into `pi_tui`—keep `pi_tui` dependent only on `pi_ai` and `pi_agent`.
- **Skip:** `packages/ai` wire decoders, `packages/mcp`, `packages/chord`, `packages/durable`, `packages/evals`.

### `bloodmode` (`packages/bloodmode`, `pi_bloodmode`)
- **Docs:** core plus [slices.md](slices.md) (`pi_bloodmode` row); about 5k tokens.
- **Recipes:** "I want to run sandboxed Lua 5.1 tool-calling scripts", "I want to update `mesh_cas`, `index_db`, `budget`, `policy`, `recall_lex`, `entropy_form`, `audit`, or `actors`".
- **Reference code:** `packages/bloodmode/src/sandbox.blood` (`BloodmodeSandbox`, `execute_lua`, `execute_pipeline`, `SandboxLimits`, `SandboxOutput`), `packages/bloodmode/src/mesh_cas.blood`, `packages/bloodmode/src/index_db.blood`, `packages/bloodmode/src/budget.blood`, `packages/bloodmode/src/policy.blood` (`ToolPolicy`, `RepeatGuard`), `packages/bloodmode/src/recall_lex.blood` (`rank_tools`), `packages/bloodmode/src/entropy_form.blood`, `packages/bloodmode/src/audit.blood`, `packages/bloodmode/src/actors.blood`, `packages/bloodmode/src/declarations.blood`. **Don't copy:** unbounded script execution. Always enforce `SandboxLimits` and `ToolPolicy`.
- **Skip:** `packages/tui`, `packages/chord`, `packages/durable`, `packages/evals`, `docs/benchmarks.md`.

### `jobs` (`packages/jobs` (`pi_jobs`) and `jobs` tool)
- **Docs:** core plus [packages-jobs.md](packages-jobs.md) and [slices.md](slices.md) (`pi_jobs` row).
- **Recipes:** "I want to run or tail a background OS process", "I want to update job spooling, watchdogs, or `bloodypi jobs`".
- **Reference code:** `packages/jobs/src/lib.blood` (`start_job`, `wait_job`, `tail_job`, `stop_job`, `list_jobs`, `close_job`), `packages/jobs/src/runner.blood`, `packages/jobs/src/spool.blood`, `packages/jobs/src/jobs.blood`, `packages/jobs/src/serve.blood`, `packages/coding-agent/src/tools/jobs.blood`.
- **Skip:** `packages/tui`, `packages/ai`, `packages/chord`, `packages/durable`, `packages/evals`.

### `repomap` (`packages/repomap` (`pi_repomap`) and `map` tool)
- **Docs:** core plus [packages-repomap.md](packages-repomap.md) and [slices.md](slices.md) (`pi_repomap` row).
- **Recipes:** "I want to sketch, focus, dwell, or compute change impact on a repository", "I want to update `.blood` symbol/call extraction or `pi_repomap.substrate`".
- **Reference code:** `packages/repomap/src/ops.blood` (`sketch`, `focus`, `dwell`, `impact`, `sync`, `status`), `packages/repomap/src/extract.blood`, `packages/repomap/src/heat.blood`, `packages/repomap/src/substrate.blood` (`assemble_fact_graph`, `diffuse_mass`, `certify_diffusion`, `solve_diffusion`), `packages/coding-agent/src/tools/map.blood`.
- **Skip:** `packages/tui`, `packages/ai`, `packages/chord`, `packages/durable`, `packages/evals`.

### `review` (`packages/review` (`pi_review`) and `review` tool)
- **Docs:** core plus [packages-review.md](packages-review.md) and [slices.md](slices.md) (`pi_review` row).
- **Recipes:** "I want to run structural review on staged, working-tree, or range diffs", "I want to enforce architectural boundary policies or update `.blood` callable metrics".
- **Reference code:** `packages/review/src/engine.blood` (`ReviewEngine`), `packages/review/src/review.blood` (`review_models`, `validate_options`), `packages/review/src/policy.blood` (`budget`, `evidence`, `fit`, `matching_boundaries`), `packages/review/src/metrics.blood` (`extract_metrics`, `MetricsCache`), `packages/review/src/snapshot.blood` (`SnapshotReader`), `packages/review/src/render.blood` (`render_report`, `render_json`), `packages/coding-agent/src/tools/review.blood`.
- **Skip:** `packages/tui`, `packages/ai`, `packages/chord`, `packages/durable`, `packages/evals`.

### `durable` (`packages/durable` — `pi_durable`)
- **Docs:** core plus [slices.md](slices.md) (`pi_durable` row and `Carry-over`); about 5k tokens.
- **Recipes:** "I want to persist durable conversations, tasks, or WAL records", "I want to configure `RetryPolicy` or `WalStorage`".
- **Reference code:** `packages/durable/src/storage.blood` (`MemStorage`, `WalStorage`, `WalRecord`), `packages/durable/src/tasks.blood` (`TaskRecord`, `TaskStatus`, `Signal`, `TimerSpec`), `packages/durable/src/harness.blood` (`RetryPolicy`), `packages/durable/src/errors.blood` (`DurableError`). **Don't copy:** Node/workerd-specific runtime assumptions—Blood targets native `std.tasks` and `std.sys.Fs`.
- **Skip:** `packages/tui`, `packages/ai` wire decoders, `packages/evals`, `docs/benchmarks.md`.

### `chord` (`packages/chord` — `pi_chord`)
- **Docs:** core plus [slices.md](slices.md) (`pi_chord` row and `Carry-over`); about 5k tokens.
- **Recipes:** "I want to register contracts or documents on `ChordHost`", "I want to enqueue or claim jobs in `JobQueue`".
- **Reference code:** `packages/chord/src/host.blood` (`ChordHost`, `HostState`), `packages/chord/src/jobs.blood` (`JobQueue`, `JobRecord`, `JobStatus`), `packages/chord/src/registries.blood` (`Registry`, `RegistryEntry`), `packages/chord/src/documents.blood` (`DocumentAddress`, `DocumentHistory`, `DocumentRecord`). **Don't copy:** JS `WeakMap` GC-test patterns verbatim—adapt ownership and cleanup to Blood's value/move semantics.
- **Skip:** `packages/tui`, `packages/ai`, `packages/evals`, `docs/benchmarks.md`.

### `coding-agent` (`packages/coding-agent` — `pi_coding_agent`)
- **Docs:** core plus [AGENTS.md](../AGENTS.md) and [benchmarks.md](benchmarks.md) (for CLI startup/RSS); about 7k tokens.
- **Recipes:** "I want to add a CLI flag or subcommand", "I want to add an RPC command", "I want to change session persistence or HTML export", "I want to change `--mode json` event output".
- **Reference code:** `packages/coding-agent/src/main.blood`, `packages/coding-agent/src/args.blood`, `packages/coding-agent/src/subcommands.blood` (`auth login <provider>`, `auth logout <provider>`), `packages/coding-agent/src/model_defaults.blood` (`default_model_per_provider`, `default_model_for_provider`, `pick_default_model`), `packages/coding-agent/src/virtual_models.blood` (`VirtualModel`, `load_virtual_models`, `resolve_virtual_model`), `packages/coding-agent/src/usage_totals.blood` (`SessionUsageTotals`, `compute_session_stats`, `format_session_stats`), `packages/coding-agent/src/session_ops.blood` (`clone_session`, `import_session`, `export_session_auto`, `share_session_gist`, `collect_bug_report`), `packages/coding-agent/src/trust.blood` (`save_project_trust`), `packages/coding-agent/src/print_mode.blood` (`run_text`, `run_json`), `packages/coding-agent/src/rpc_mode.blood` (`LfLineReader`, `handle_rpc_line`, `run_rpc_loop`), `packages/coding-agent/src/export_html.blood` (`render_session_html`, `export_session_file`), `packages/coding-agent/src/session.blood` (`SessionManager`), `packages/coding-agent/src/linux.blood` (`pi_coding_agent.linux`: `resolve_cwd`, `copy_to_clipboard`, `paste_from_clipboard`, `open_in_external_editor`, `load_omarchy_theme`), `packages/coding-agent/src/doctor.blood` (`pi_coding_agent.doctor`: `run_doctor`, `collect_doctor_report`), `packages/coding-agent/src/package_manager.blood` (`pi_coding_agent.package_manager`: `install_package`, `remove_package`, `list_packages`, `update_packages`). **Don't copy:** `sleep` loops in tests or `$PWD`-based path resolution.
- **Skip:** `packages/chord`, `packages/durable`, `packages/evals`.

### `evals` (`packages/evals` — `pi_evals`)
- **Docs:** core plus [slices.md](slices.md) (`pi_evals` row and `Carry-over`); about 5k tokens.
- **Recipes:** "I want to define an `EvalPlan` or run `run_eval_plan`", "I want to format markdown or JSON eval reports".
- **Reference code:** `packages/evals/src/plan.blood` (`EvalPlan`, `EvalCase`, `EvalAssertion`), `packages/evals/src/harness.blood` (`run_eval_plan`, `EvalRunResult`, `EvalCaseResult`, `AssertionResult`), `packages/evals/src/report.blood` (`format_markdown_report`, `format_json_report`). **Don't copy:** live-provider API calls in default `blood test`—gate real-provider evals behind explicit env flags.
- **Skip:** `packages/tui`, `packages/chord`, `packages/durable`.
