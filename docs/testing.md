# Testing and verification

BloodyPi validates behavior on real filesystems, real OS processes, loopback HTTP servers, and real VT/ANSI PTYs without paying full-binary cost for every rule. Pick the cheapest real tier that proves the rule under test.

## Pi test scripts

From the repository root, [test.sh](../test.sh) runs the workspace or a supplied command with a fresh home, temporary directory and Blood database. It passes through the toolchain cache and omits provider credentials. It uses `tini` or `docker-init` when available to reap detached processes in containers. This isolates configuration and leaves normal filesystem and network access in place.

```bash
./test.sh
./test.sh --release
./test.sh scripts/test-suite.sh coding-agent --list
./test.sh scripts/test-suite.test.sh
./test.sh scripts/test-suite.sh durable
./test.sh scripts/test-suite.sh chord
./test.sh scripts/test-suite.sh other
./test.sh blood test packages/ai/scripts/test
./test.sh blood test packages/agent/scripts/test
./test.sh blood test packages/mcp/scripts/test
./test.sh blood test packages/tui/scripts/test
./test.sh blood test packages/coding-agent/scripts/test/read_tests.blood
```

[scripts/test-suite.sh](../scripts/test-suite.sh) follows Pi's suite names. `other` discovers the remaining packages from their manifests. The coding-agent selector runs only `packages/coding-agent/scripts/test/`. Keep one native copy of each case and record its original Pi test path in the parity ledger.

CI uses `python3 .agents/skills/coding-agent-layout/scripts/check-layout.py --local` to check source locations, test placement and ledger targets without fetching Pi. It runs [scripts/test-suite.test.sh](../scripts/test-suite.test.sh) to compare the four groups with workspace discovery. The check rejects gaps and overlap. It also compares the AI, agent, MCP and TUI test directories with their workspace namespaces so tests added under `src/` cannot silently bypass the package suites.

## Real-runtime test ladder

| Tier | What runs | Typical files and harnesses | Use when the rule is about |
| --- | --- | --- | --- |
| **Pure** | Blood `test` functions directly with no filesystem or process I/O | `packages/*/scripts/test/*_tests.blood` across all 15 packages (`args`, `edit_diff`, `source`, `output`, `store`, `discovery`, `exposure`, `protocol`, `auth_guidance`, `virtual_models`, `heat`, `policy`) | Parsing, formatting, JSON/NDJSON framing, schema validation, BM25/fuzzy ranking, pure state transitions |
| **Property, formal model, and fuzz** | Seeded `std.Tape` property tests executed directly and with `blood test --fuzz 100`, plus `pkg/verify` (`verify.Model`, `verify.Sut`, `verify.property`) stateful exploration and shrinking | `scripts/test/property_fuzz_tests.blood`, `scripts/test/model_verify_tests.blood` | Codec round-trips, multi-op `edit_diff`, UTF-8 truncation caps, arbitrary-chunk `LfLineReader`, deterministic `validate_config_json`, and stateful `SessionManager` and `LiveQueues` conformance |
| **Sanitizers** | Release ASan, TSan, and `--fuzz 100` gate | `packages/coding-agent/scripts/verify-sanitizers.sh` | Memory safety across 83 release tests, race-free `FileMutationQueue` and `agent` plus `rpc` concurrency, and seeded fuzz stability |
| **Store and FS** | Blood `test` functions against isolated `TempDir` directories, SQLite WAL files, real OS files, and `packages/coding-agent/scripts/test/fixtures/` | `session-manager/session_tests.blood`, `export_html_tests.blood`, `settings_tests.blood`, `compaction_tests.blood`, `resources_tests.blood`, `edit_write_tests.blood`, `read_image_tests.blood`, `mesh_cas_tests.blood`, `index_db_tests.blood` | JSONL v3 persistence, HTML export, trust-gated loading, compaction file-ops, EXIF/Lanczos image reading, CAS locking, SQLite WAL |
| **Agent and loopback** | Blood `test` functions with `pi_ai.faux.FauxServer`, `MemoryCredentialService`, `InProcessToolCatalog`, persistent child processes, and loopback HTTP servers | `harness_tests.blood`, `suite_prompt_tests.blood`, `suite_queue_tests.blood`, `suite_compaction_tests.blood`, `suite_runtime_tests.blood`, `regressions_session_tests.blood`, `regressions_tools_tests.blood`, `regressions_config_tests.blood`, `runtime_tests.blood`, `rpc_tests.blood`, `mcp_tests.blood`, `bash_tests.blood`, `bloodmode_tests.blood`, `codemode_parity_tests.blood`, `agent_loop_tests.blood`, `ai_tests.blood`, `oauth_tests.blood` | Multi-turn loops, live mid-turn steering and follow-up (`LiveQueues`, `DeliveryMode`), `tool_search` activation, persistent stdio MCP lifecycles, 35-command RPC dispatch, worker gates, OAuth/SSE wire round-trips |
| **PTY and TUI** | Compiled `./bloodypi` inside a real pseudo-terminal driven by the harness’s built-in terminal emulator (evaluating CSI ECH `\x1b[NX` and cursor moves) | `.agents/skills/verify-bloodypi/scripts/verify-pty.py` | Interactive TUI layout, alternative shortcuts and unbinding across `/reload`, scrolling, mouse wheel and scrollbar drag, overlays (`ModelPicker`, `ThemePicker`, `TreeNav`), `/3d` rendering, deadlock-safe exit |
| **E2E binary and MCP conformance** | Compiled `./bloodypi` against loopback SSE mocks, local Streamable HTTP and stdio MCP servers, multi-process contention drivers, and real git repos | `.agents/skills/verify-bloodypi/scripts/verify-tools-e2e.py`, `verify-fabric-stress.py`, `verify-jobs-conformance.py`, `verify-repomap-e2e.py`, `verify-review-e2e.py`, `packages/coding-agent/scripts/run-mcp-conformance.py`, `packages/coding-agent/scripts/verify-external-oracles.py` | Full CLI startup, loopback tool execution, 3-revision MCP conformance, shared-fixture `pi` differential checks, multi-process CAS/WAL stress, detached background jobs, repository cartography, and structural review CLI parity |

## Current suite baseline

Run `blood --db "$DB_DIR" test --list packages/coding-agent` to count coding-agent tests using the isolated database below. `packages/coding-agent/package.blood` declares `verify` in `test_deps` for `scripts/test/model_verify_tests.blood` (4/4 passing in debug and `--release`).

- `packages/coding-agent/scripts/verify-sanitizers.sh` passes ASan `--release` (`83/83`), TSan `--release` (`1/1` `FileMutationQueue` and `16/16` `agent` and `rpc`), and `--fuzz 100` (`5/5` seeded `std.Tape` properties in `scripts/test/property_fuzz_tests.blood`, with 1 non-seeded concurrency test skipped by `--fuzz`).
- `packages/coding-agent/scripts/run-mcp-conformance.py --bin ./bloodypi` verifies `packages/coding-agent/scripts/mcp-conformance-baseline.json` across 24 scenarios and 3 MCP protocol revisions (`2025-03-26`, `2025-06-18`, `2025-11-25`) with 98/98 checks passing and 0 regressions.

## Coding-agent test layout

[Upstream Pi](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/coding-agent/test) keeps tests separate from production code. BloodyPi places the same groups under [packages/coding-agent/scripts/test/](../packages/coding-agent/scripts/test/). Put individual test files at that root, session-manager cases in `session-manager/`, agent sessions and their harness in `suite/`, regressions in `suite/regressions/`, and shared inputs in `fixtures/`.

The [package manifest](../packages/coding-agent/package.blood) loads `src/` as the runtime batch and `scripts/test/` as a test-only batch. Tests can share a runtime namespace to call private free functions by name. Private methods are file-local. Both `blood test packages/coding-agent` and the coding-agent suite select these cases. Use a test file path or `-k` to focus a run.

## Pi coding-agent test coverage

The [parity ledger](../packages/coding-agent/scripts/parity-ledger.json) maps upstream files to Blood modules. Its checker verifies target existence and requires a matching native file for every Pi source root module. Use `--src` to see classifications by directory. A target records a native counterpart for the file. It can group several Pi examples and does not guarantee that every upstream assertion has a native equivalent. At Pi revision `6549fef8`, 278 of 389 `.test.ts` files have native or cross-package targets. The other 111 have individual exclusion reasons, including the JavaScript extension host, Windows behavior and asynchronous operations that the native runtime serializes.

```bash
./test.sh blood test packages/coding-agent/scripts/test/{read,truncate,bash}_tests.blood
./test.sh scripts/test-suite.sh coding-agent -k "CLI end of options"
```

The following cases come from [Pi's coding-agent tests](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/coding-agent/test).

| Pi test | Native coverage |
| --- | --- |
| `args.test.ts`, `agent-dir-arg.test.ts`, `initial-message.test.ts` | `args_tests.blood` and `initial_message_tests.blood` cover value boundaries, literal prompts, attachments, startup names and invalid flag combinations. |
| `default-tools-setting.test.ts`, `settings-manager*.test.ts` | `default_tools_setting_tests.blood` and `settings_manager_tests.blood` check tool modifiers across settings layers, diagnostic draining and preserving unrelated file edits. |
| `prompt-templates.test.ts`, `frontmatter.test.ts`, `skills.test.ts` | `prompt_templates_tests.blood`, `frontmatter_tests.blood` and `skills_tests.blood` cover quoted and omitted arguments, nonrecursive substitution, YAML errors and skill discovery. |
| `session-manager/*.test.ts`, `session-context-edit.test.ts` | `session-manager/` covers session discovery, history restoration, edits, labels and a compacted session with 200,000 subsequent entries. |
| `session-id-readonly.test.ts`, `session-manager/file-operations.test.ts` | `main_tests.blood` covers exact IDs, shared directories, fork collisions and settings. `suite/regressions/session_persistence_tests.blood` reopens the first prompt during generation and checks rollback after failed writes. |
| `model-resolver.test.ts` | `model_reference_tests.blood` and `model_resolution_tests.blood` cover catalog order, provider URLs, literal colons, slashes, suffixes, ambiguous IDs and the model sent to the provider. |
| `model-scope-session-replacement.test.ts`, `suite/agent-session-model-extension.test.ts` | `model_scope_tests.blood` covers native scope selection, cycling, thinking levels and session replacement. JavaScript extension hooks remain excluded. |
| `resource-loader.test.ts`, `default-tools-setting.test.ts` | `resources_tests.blood` checks explicit paths with discovery off. `default_tools_setting_tests.blood` compares tool lists sent to the provider before and after reload. |
| `rpc-prompt-response-semantics.test.ts`, `suite/agent-session-retry-events.test.ts` | `rpc_tests.blood` covers live queue clearing, streaming acknowledgments and operation-specific cancellation. |
| `suite/agent-session-compaction.test.ts` | `suite/regressions/compaction_recovery_tests.blood` covers short responses, normal output limits and a single retry. |
| `suite/agent-session-prompt.test.ts` | `suite/suite_prompt_tests.blood` checks that skill commands send the body and arguments once, omit frontmatter and leave unknown, unreadable or disabled commands unchanged. |
| `agent-session-retry.test.ts`, `suite/agent-session-retry-events.test.ts` | `suite/suite_retry_tests.blood` checks the original request body, retry cap, cancellation, tool execution count and settlement on loopback. |
| `suite/regressions/` | `compaction_recovery_tests.blood` checks overflow, truncated summaries and retries. `json_stream_tests.blood` measures wire size and checks usage. `reload_tests.blood` covers model cache replacement, subscription lifetime and theme fallback. |
| `suite/regressions/7269-cli-end-of-options.test.ts` | `suite_prompt_tests.blood` checks that dash-prefixed prompts reach the session unchanged after `--` and `@file` still names an attachment. |
| `read-streaming.test.ts` | `read_tests.blood` compares streamed reads against whole-file selection for 12 inputs, 5 offsets and 4 limits (240 cases). Both paths use `truncate_head`. Separate assertions cover selected byte and line counts, continuation offsets, empty rows, UTF-8 boundaries and both output caps. BloodyPi sends text separately from truncation metadata and omits the duplicate `truncation.content` field. |
| `truncate-surrogates.test.ts` | `truncate_tests.blood` checks grep at and across the 500-unit cutoff. `property_fuzz_tests.blood` compares the retained prefix to Blood's UTF-16 codec. |
| `tools.test.ts` | `bash_tests.blood` checks line-only spills and the tail of a long line followed by a blank CRLF row. `truncate_tests.blood` covers blank rows and UTF-8 byte limits. |

## Test fixtures

`packages/coding-agent/scripts/test/fixtures/` holds real inputs shared by the test suites:

- `assistant-message-with-thinking-code.json` exercises HTML export with thinking blocks, omitted signatures, and fenced TypeScript blocks.
- `before-compaction.jsonl` and `large-session.jsonl` exercise compaction and tree handling against realistic session histories.
- `skills/` holds 14 skill fixture directories covering valid skills, YAML errors, name validation, nested discovery, and root preference.
- `skills-collision/` holds `first/` and `second/` skill trees for first-wins collision checks.

## Running tests in shared worktrees

Always set `TMPDIR=/var/tmp` and pass an isolated `--db $(mktemp -d /var/tmp/blood-XXXX)` database directory so concurrent `blood` invocations never contend on a shared build cache.

Check, lint, and test the entire workspace:

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check
blood --db "$DB_DIR" lint
blood --db "$DB_DIR" test
blood --db "$DB_DIR" test --release
```

Run targeted tests for one package or test filter during development:

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" test packages/coding-agent
blood --db "$DB_DIR" test --fuzz 100 packages/coding-agent/scripts/test/property_fuzz_tests.blood
blood --db "$DB_DIR" test packages/bloodmode
blood --db "$DB_DIR" test -k pi_mcp
blood --db "$DB_DIR" test -k pi_agent
```

Build the release binary and run verification scripts:

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" build pi_coding_agent.main --release -o ./bloodypi
./bloodypi --version
```

## Verification gate scripts

Run the full workspace verification gate (`check`, `lint`, `test`, `test --release`, and release build):

```bash
./.agents/skills/verify-bloodypi/scripts/verify-gates.sh
python3 ./.agents/skills/coding-agent-layout/scripts/check-layout.py --full --bin ./bloodypi
./packages/coding-agent/scripts/verify-sanitizers.sh
python3 ./packages/coding-agent/scripts/run-mcp-conformance.py --bin ./bloodypi
./packages/coding-agent/scripts/generate-schemas.sh --check
./packages/coding-agent/scripts/generate-references.sh --check
python3 ./packages/coding-agent/scripts/check-parity-ledger.py
python3 ./packages/coding-agent/scripts/verify-external-oracles.py --bin ./bloodypi
BLOODYPI_BIN=./bloodypi ./packages/coding-agent/examples/run-all.sh
```

- `check-layout.py --full --bin ./bloodypi` runs the layout, `docs/docs.json`, schema, and parity ledger rules plus `generate-schemas.sh --check`, `generate-references.sh --check`, and `examples/run-all.sh`.
- `verify-external-oracles.py --bin ./bloodypi` runs three oracles. Oracle 1 cross-checks all 5 JSON Schemas against independent fixture validation. Oracle 2 runs 4 shared fixture suites (`before-compaction.jsonl`, `large-session.jsonl`, `fixtures/skills/`, `fixtures/skills-collision/`) through both `./bloodypi` and `/home/utopia/.local/bin/pi`. Oracle 3 verifies `docs/docs.json` zero-orphan and zero-slug-collision rules, Markdown links, package citations, and `generate-references.sh --check`.

`examples/run-all.sh` exercises workspace member `pi_coding_agent_examples` (`packages/coding-agent/examples/package.blood`, enabled by root `package.blood`). It runs all 14 offline `FauxServer` SDK examples (`packages/coding-agent/examples/src/{sdk_01_minimal,sdk_02_custom_model,sdk_03_custom_prompt,sdk_04_skills,sdk_05_tools,sdk_06_extensions,sdk_07_context_files,sdk_08_prompt_templates,sdk_09_api_keys_and_oauth,sdk_10_settings,sdk_11_sessions,sdk_12_full_control,sdk_13_session_runtime,sdk_14_bloodmode_mcp}.blood`), `packages/coding-agent/examples/src/rpc_client.blood`, `packages/coding-agent/examples/bloodmode/{01_repo_audit,02_batch_transform,03_branch_checkpoint}.lua`, and the 4 existing sample scripts.

Run individual real-binary verification suites against `./bloodypi`:

```bash
python3 ./.agents/skills/verify-bloodypi/scripts/verify-pty.py --bin ./bloodypi
python3 ./.agents/skills/verify-bloodypi/scripts/verify-tools-e2e.py --bin ./bloodypi
python3 ./.agents/skills/verify-bloodypi/scripts/verify-fabric-stress.py --bin ./bloodypi
python3 ./.agents/skills/verify-bloodypi/scripts/verify-jobs-conformance.py --bin ./bloodypi
python3 ./.agents/skills/verify-bloodypi/scripts/verify-repomap-e2e.py --bin ./bloodypi
python3 ./.agents/skills/verify-bloodypi/scripts/verify-review-e2e.py --bin ./bloodypi
```

## Tool resource benchmark

Run isolated loopback scenarios for the session's built-in tools on Linux:

```bash
python3 ./.agents/skills/verify-bloodypi/scripts/benchmark-tools.py --bin ./bloodypi
python3 ./.agents/skills/verify-bloodypi/scripts/benchmark-tools.py --bin ./bloodypi --tool grep --tool bash --json
```

Each scenario starts a fresh agent and verifies one tool call. Elapsed and CPU time include agent startup and loopback overhead; CPU also includes child processes reaped by the agent. Sampled agent peak resident set size (RSS) uses Linux `/proc` and may miss a final peak; it excludes child processes. The JSON report also includes `wait4` peak RSS, which may include inherited pre-exec memory from the runner process and is not aggregate process-tree memory. Detached jobs and the mock server are excluded. These are scenario measurements, not exact resource attribution to tool code. The `jobs` case only lists jobs; this is not a benchmark of detached workloads. Linux `pidfd_open` is required.

## Test file layout map

### `packages/coding-agent` (`pi_coding_agent`)

| Test file | Primary tier | Scope |
| --- | --- | --- |
| `scripts/test/args_tests.blood` | Pure | CLI option parsing, global profile selection, the `--` boundary and redacted API keys |
| `scripts/test/crash_log_tests.blood` | Store / FS | Crash record redaction |
| `scripts/test/linux_helpers_tests.blood` | Pure | Clipboard fallback and open targets |
| `scripts/test/main_tests.blood` | Store / FS | Initial session and fork selection |
| `scripts/test/model_defaults_tests.blood` | Pure | Provider defaults and model selection |
| `scripts/test/secrets_tests.blood` | Pure | Credential wrapping and redaction |
| `scripts/test/adopt_tests.blood` | Pure / Store | Keybindings, `output_guard`, `crash_log`, `package_manager`, `doctor`, and CLI args |
| `scripts/test/agent_tests.blood` | Agent / Loopback | `AgentSession`, turn streaming, tool dispatch, and print/JSON flows |
| `scripts/test/cli_subcommand_tests.blood` | Pure / Store | `cli.*` subcommand parsing, routing, trust gating, `auth`, `mcp`, `models`, `config`, and `packages` |
| `scripts/test/cli_tests.blood` | Pure / Store | CLI parsing, stdin and initial prompt assembly, validation and subcommand execution |
| `scripts/test/rpc_entry_tests.blood` | Pure | RPC default mode, option forwarding and explicit overrides |
| `scripts/test/compaction_tests.blood` | Pure / Store | File-ops tracking, 2,000-char tool truncation, cut-point safety, compaction, and branch summary |
| `scripts/test/core_tests.blood` | Pure / Store | Core session, settings, and helper behavior |
| `scripts/test/export_html_tests.blood` | Store / FS | Themes, `fixtures/assistant-message-with-thinking-code.json`, XSS escaping, ANSI SGR, diffs, sidebar, and UTF-8 `entry_preview` bounds (6 tests) |
| `scripts/test/suite/harness_tests.blood` | Agent / Loopback | Shared zero-network `Harness` and `HarnessOptions` over `pi_ai.faux.FauxServer`, temp `cwd` and `agent_dir`, and `SessionRuntime` |
| `scripts/test/linux_tests.blood` | Pure / Store | Linux cwd, text clipboard, external editor, Omarchy themes and XDG paths |
| `scripts/test/mcp_tests.blood` | Store / Agent | Trust gating, `std.Redacted` secrets, exposure overrides, HTTP version negotiation and reconnects, persistent stdio, resource pagination failures, session cleanup and coordinated namespace readiness |
| `scripts/test/schemas_tests.blood` | Pure / Store | Config schema validation (`validate_config_json`, `$ref`, `$defs`, `patternProperties`), runtime schema diagnostics, rendered metadata, committed `schemas/` drift guard, and `docs/models-configuration.md` drift guard and validation of model overrides |
| `scripts/test/model_tests.blood` | Pure / Store | `model_catalog`, `auth_guidance`, `model_defaults`, and `virtual_models` fallback routing |
| `scripts/test/model_verify_tests.blood` | Formal / Property | `verify.Model` and `verify.Sut` `explore` plus `conform` for `SessionManager` and `LiveQueues`, and shrinking `verify.property` checks for `edit_diff` and `pi_schema` (4 tests) |
| `scripts/test/parity_tests.blood` | Pure / Store | Upstream Pi parity for virtual models, usage totals, session ops, trust, and auth login/logout |
| `scripts/test/property_fuzz_tests.blood` | Property / Fuzz | 5 seeded `std.Tape` properties (`session` v3 round-trip, `edit_diff`, UTF-8 `truncate`, `LfLineReader`, `validate_config_json`) plus 8-task `FileMutationQueue` concurrency check (6 tests) |
| `scripts/test/suite/regressions/regressions_config_tests.blood` | Store / FS | Config regressions including skill precedence, `fixtures/skills/`, `fixtures/skills-collision/`, `!cmd` auth, UTF-8 BOM stripping, and manifest arrays (8 tests) |
| `scripts/test/suite/regressions/regressions_session_tests.blood` | Agent / Loopback | Session and runtime regressions including `.Length` tool-call omission, thinking-level preservation, empty `.Stop` text, `session_info_changed`, symlinked discovery, and branch targets (12 tests) |
| `scripts/test/suite/regressions/regressions_tools_tests.blood` | Store / Agent | Tool regressions including `./` glob stripping, symlinked `find` dirs, wildcard allowlists/excludes, multi-op `edit`, `read`, `grep`, `ls`, `write`, and `path_utils` (10 tests) |
| `scripts/test/resources_tests.blood` | Store / FS | Trust-gated skills, frontmatter/skill validation, collisions, prompt templates, themes, context files, and dynamic `<codemode>` system prompt (15 tests) |
| `scripts/test/rpc_tests.blood` | Agent / Loopback | Strict LF framing, typed 35-command protocol parsing, and `SessionRuntime` RPC execution (12 tests) |
| `scripts/test/runtime_tests.blood` | Agent / Loopback | `CredentialService`, trust-gated `AgentServices`, dynamic `AgentToolHost`, and `SessionRuntime` lifecycle (11 tests) |
| `scripts/test/session-manager/session_tests.blood` | Store / FS | JSONL v3 persistence, UUIDv4 filenames, branching, `codemode-store` isolation, all 11 entry kinds, v1 to v3 migration, session ops, and usage rollup (20 tests) |
| `scripts/test/settings_tests.blood` | Pure / Store | Typed `settings.json` schema diagnostics and canonical ancestor-walk `ProjectTrustStore` (8 tests) |
| `scripts/test/suite/suite_compaction_tests.blood` | Agent / Loopback | Chained compaction file-ops, branch summary, thinking-level preservation across `branch_to`, and `fixtures/before-compaction.jsonl` and `fixtures/large-session.jsonl` (5 tests) |
| `scripts/test/suite/suite_prompt_tests.blood` | Agent / Loopback | Single and multi-turn prompts, text and JSON print streams, CLI end-of-options handling, thinking deltas, 429 `Retry-After`, overflow compaction retry, tool allowlists, and print text/JSON |
| `scripts/test/suite/suite_queue_tests.blood` | Agent / Loopback | Mid-turn steering skip with synthetic error tool results, `follow_up` single `agent_settled`, and `one-at-a-time` vs `all` `DeliveryMode` (6 tests) |
| `scripts/test/suite/suite_runtime_tests.blood` | Agent / Loopback | Lifecycle and `reload_services`, `run_bash`, virtual model failover across two `FauxServer` instances, `bloodmode` branch store, and deferred `tool_search` activation (5 tests) |
| `scripts/test/interactive_tests.blood` | Store / Agent | Trust-gated themes, session projections, and slash-command handlers on `SessionRuntime` (7 tests) |
| `scripts/test/bash_tests.blood` | Agent / OS Process | Streaming `bash` execution, process-group kill, cancellation, and 1 MiB structured output spill |
| `scripts/test/bloodmode_tests.blood` | Agent / Loopback | `bloodmode` codemode parity, `CatalogModelBridge`, branch store commit/rollback, MCP namespaces, and output rendering |
| `scripts/test/edit_write_tests.blood` | Store / Concurrent | `edit_diff`, atomic multi-op `edit`, `write`, file-symlink target preservation, and concurrent `FileMutationQueue` serialization (8 tests) |
| `scripts/test/foundation_tests.blood` | Pure / Concurrent | `result`, `context`, `path_utils`, `truncate`, `output_accumulator`, and `FileMutationQueue` |
| `scripts/test/read_tests.blood` | Store / FS | Streaming text selection, continuation notices and truncation metadata |
| `scripts/test/read_image_tests.blood` | Store / FS | Pure-Blood magic-byte sniffing, EXIF orientation, BMP conversion, Lanczos resizing, and streaming `read` |
| `scripts/test/search_catalog_tests.blood` | Pure / Store | `ToolCatalog`, deferred `tool_search` activation, `grep`, `find`, and `ls` |
| `scripts/test/truncate_tests.blood` | Pure | Grep character limits and Bash tail byte and line boundaries |
| `scripts/test/tools_tests.blood` | Store / Agent | Built-in `ToolRegistry`, `BuiltinTool` dispatch, schema validation, and catalog wiring |

### `packages/bloodmode` (`pi_bloodmode`)

| Test file | Primary tier | Scope |
| --- | --- | --- |
| `packages/bloodmode/scripts/test/codemode_parity_tests.blood` | Pure / Agent | `@options` parsing, `tools.*`, `text`/`image`/`console`/`return`/`exit`, `store`/`load`, `api(...)`, `models.*` max-4 concurrency, `WorkerGate` FIFO queue, and hard output caps |
| `packages/bloodmode/scripts/test/bloodmode_runtime_tests.blood` | Store / Agent | Persistent actors, mailboxes, BM25 memory, guest Lua repair, detached `TaskRunner`, and sandbox builtins |
| `packages/bloodmode/scripts/test/mesh_cas_tests.blood` | Store / FS | Atomic CAS `mesh_cas` persistence, tombstones, decisions, and stale-lock reaping |
| `packages/bloodmode/scripts/test/index_db_tests.blood` | Store / FS | SQLite `IndexDb` WAL-mode CRUD for conversations, actors, mailboxes, memory notes, and decisions |
| `packages/bloodmode/scripts/test/storage_kernel_tests.blood` | Pure | Linearizable CAS storage transition kernel and revision boundary tests |
| `packages/bloodmode/scripts/test/runtime_replay_tests.blood` | Pure | `CODEMODE_SOURCE_GRAMMAR`, host/worker RPC protocol, and deterministic replay sessions |

### Other workspace packages

- [AI regression map](../packages/ai/README.md#regression-tests) covers adapter-specific stream termination, request budgets, model overrides, auth, catalog pipeline (`packages/ai/catalog/`), utils, and wire compat. Shared loopback helpers live in `packages/ai/scripts/test/ai_tests.blood`. The live session checks in `packages/coding-agent/scripts/test/suite/regressions/provider_stream_tests.blood` count requests, retries and actual tool executions.
- `./test.sh blood test packages/mcp/scripts/test` exercises the [MCP regressions](../packages/mcp/README.md#regression-tests) with persistent child processes, `InMemoryTransport`/`MockMcpServer`, OAuth discovery/loopback, stateless `2026-07-28`, and scripted HTTP responses.
- The [agent regression map](../packages/agent/README.md#regression-tests) covers `packages/agent/scripts/test/` (`proxy`, `Agent` facade, `AgentHooks`, `StreamProvider`, and shared loopback fixtures). `packages/coding-agent/scripts/test/suite/regressions/agent_transcript_tests.blood` verifies call IDs, errors, details and durations through RPC and reopened sessions.
- The [TUI regression map](../packages/tui/README.md#regression-tests) covers `packages/tui/scripts/test/` (including terminal protocols, composable layout widgets, main-screen rendering, and generic overlay geometry). Use `packages/coding-agent/scripts/test/{keybindings_tests,interactive_queue_tests,external_editor_tests,interactive_components_tests}.blood` for keybinding reload, prompt delivery, external editing, extension dialogs, and program status/resume reporters. The PTY suite exercises the compiled binary with isolated settings.
- `packages/jobs/scripts/test/jobs_tests.blood`, `packages/repomap/scripts/test/{repomap_tests,repomap_math_tests,repomap_corpus_tests}.blood`, and `packages/review/scripts/test/{review_tests,review_parity_tests}.blood` cover domain conformance and mathematical/parity test suites.
- `packages/schema/scripts/test/{schema_tests,formats_tests}.blood`, `packages/telemetry/scripts/test/{telemetry_tests,conformance_tests}.blood`, `packages/env/scripts/test/{env_tests,paths_conformance_tests}.blood`, `packages/durable/scripts/test/{durable_tests,session_tx_tests,harness_scheduler_tests,storage_conformance_tests}.blood`, `packages/chord/scripts/test/{chord_tests,delta_watch_tests,staging_sync_tests}.blood`, and `packages/evals/scripts/test/evals_tests.blood` cover package unit and conformance tests.

## Assertion and isolation discipline

- Never wait with `sleep`. Wait on process exit, explicit condition/channel signals, or log patterns under a hard timeout (`timeout 900`).
- Keep credentials synthetic. Never read, print, or log real keys from `~/.bloodypi/agent/auth.json` or live environment variables in tests. Use `MemoryCredentialService` or isolated temp `BLOODYPI_AGENT_DIR` directories.
- Leave zero residue. Write all test artifacts under a per-test temp directory (`TempDir` or `mktemp -d /var/tmp/...`) and shut down child processes, `FauxServer`, and `McpRuntimeHandle` handles before returning.
- Assert whole outputs and work counts. Compare exact lists, structured JSON fields, call counts, and peak concurrency counts rather than loose substring checks or wall-clock timing thresholds.
