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
./test.sh blood test packages/coding-agent/src/core/tools/read_tests.blood
```

[scripts/test-suite.sh](../scripts/test-suite.sh) follows Pi's suite names. `other` discovers the remaining packages from their manifests. Blood discovers inline, sibling and cross-module tests itself. Keep one native copy of each case and record its original Pi test path in the parity ledger.

CI runs [scripts/test-suite.test.sh](../scripts/test-suite.test.sh) to compare the four groups with workspace discovery. A missing or overlapping test fails the check.

## Real-runtime test ladder

| Tier | What runs | Typical files and harnesses | Use when the rule is about |
| --- | --- | --- | --- |
| **Pure** | Blood `test` functions directly with no filesystem or process I/O | `packages/*/src/*_tests.blood` pure cases (`args`, `edit_diff`, `source`, `output`, `store`, `discovery`, `exposure`, `protocol`, `auth_guidance`, `virtual_models`, `heat`, `policy`) | Parsing, formatting, JSON/NDJSON framing, schema validation, BM25/fuzzy ranking, pure state transitions |
| **Property, formal model, and fuzz** | Seeded `std.Tape` property tests executed directly and with `blood test --fuzz 100`, plus `pkg/verify` (`verify.Model`, `verify.Sut`, `verify.property`) stateful exploration and shrinking | `src/tests/property_fuzz_tests.blood`, `src/tests/model_verify_tests.blood` | Codec round-trips, multi-op `edit_diff`, UTF-8 truncation caps, arbitrary-chunk `LfLineReader`, deterministic `validate_config_json`, and stateful `SessionManager` and `LiveQueues` conformance |
| **Sanitizers** | Release ASan, TSan, and `--fuzz 100` gate | `packages/coding-agent/scripts/verify-sanitizers.sh` | Memory safety across 83 release tests, race-free `FileMutationQueue` and `agent` plus `rpc` concurrency, and seeded fuzz stability |
| **Store and FS** | Blood `test` functions against isolated `TempDir` directories, SQLite WAL files, real OS files, and `packages/coding-agent/fixtures/` | `session/session_tests.blood`, `export_html/export_html_tests.blood`, `settings/settings_tests.blood`, `compaction_tests.blood`, `resources/resources_tests.blood`, `edit_write_tests.blood`, `read_image_tests.blood`, `mesh_cas_tests.blood`, `index_db_tests.blood` | JSONL v3 persistence, HTML export, trust-gated loading, compaction file-ops, EXIF/Lanczos image reading, CAS locking, SQLite WAL |
| **Agent and loopback** | Blood `test` functions with `pi_ai.faux.FauxServer`, `MemoryCredentialService`, `InProcessToolCatalog`, persistent child processes, and loopback HTTP servers | `harness.blood`, `suite_prompt_tests.blood`, `suite_queue_tests.blood`, `suite_compaction_tests.blood`, `suite_runtime_tests.blood`, `regressions_session_tests.blood`, `regressions_tools_tests.blood`, `regressions_config_tests.blood`, `runtime_tests.blood`, `rpc_tests.blood`, `mcp_tests.blood`, `bash_tests.blood`, `bloodmode_tests.blood`, `codemode_parity_tests.blood`, `loop_tests.blood`, `ai_tests.blood`, `oauth_tests.blood` | Multi-turn loops, live mid-turn steering and follow-up (`LiveQueues`, `DeliveryMode`), `tool_search` activation, persistent stdio MCP lifecycles, 35-command RPC dispatch, worker gates, OAuth/SSE wire round-trips |
| **PTY and TUI** | Compiled `./bloodypi` inside a real pseudo-terminal driven by `pyte` (evaluating CSI ECH `\x1b[NX` and cursor moves) | `.agents/skills/verify-bloodypi/scripts/verify-pty.py` | Interactive TUI layout, scrolling, mouse wheel and scrollbar drag, overlays (`ModelPicker`, `ThemePicker`, `TreeNav`), `/3d` rendering, deadlock-safe exit |
| **E2E binary and MCP conformance** | Compiled `./bloodypi` against loopback SSE mocks, local Streamable HTTP and stdio MCP servers, multi-process contention drivers, and real git repos | `.agents/skills/verify-bloodypi/scripts/verify-tools-e2e.py`, `verify-fabric-stress.py`, `verify-jobs-conformance.py`, `verify-repomap-e2e.py`, `verify-review-e2e.py`, `packages/coding-agent/scripts/run-mcp-conformance.py`, `packages/coding-agent/scripts/verify-external-oracles.py` | Full CLI startup, loopback tool execution, 3-revision MCP conformance, shared-fixture `pi` differential checks, multi-process CAS/WAL stress, detached background jobs, repository cartography, and structural review CLI parity |

## Current suite baseline

Run `blood --db "$DB_DIR" test --list packages/coding-agent` to count both sibling and inline tests using the isolated database below. `packages/coding-agent/package.blood` declares `verify` in `test_deps` for `src/tests/model_verify_tests.blood` (4/4 passing in debug and `--release`).

- `packages/coding-agent/scripts/verify-sanitizers.sh` passes ASan `--release` (`83/83`), TSan `--release` (`1/1` `FileMutationQueue` and `16/16` `agent` and `rpc`), and `--fuzz 100` (`5/5` seeded `std.Tape` properties in `src/tests/property_fuzz_tests.blood`, with 1 non-seeded concurrency test skipped by `--fuzz`).
- `packages/coding-agent/scripts/run-mcp-conformance.py --bin ./bloodypi` verifies `packages/coding-agent/scripts/mcp-conformance-baseline.json` across 24 scenarios and 3 MCP protocol revisions (`2025-03-26`, `2025-06-18`, `2025-11-25`) with 96/98 checks passing and 0 regressions.

## Test layout rationale (Phase 0 Experiment 1)

Measured builds in an isolated sandbox compared three layouts for `packages/coding-agent` tests.

| Layout | Incremental 1-line test edit | Incremental 1-line lib edit | Lint and discovery notes |
| --- | --- | --- | --- |
| Sibling `*_tests.blood` plus `src/tests/` (current) | 672 ms | 430 ms | `unwired_export=0`, single-target `blood test packages/coding-agent` discovery, white-box access |
| A root-level `test/` directory via `package.blood` `batches` | 928 ms (+38%) | 736 ms (+71%) | `unwired_export=0`, requires explicit `batches` globs outside `src/` |
| Separate workspace package (`packages/coding-agent-tests`) | 1,103 ms (+64%) | 1,139 ms (+165%) | `unwired_export=1` false positive, splits package test discovery, blocks `priv` white-box tests |

Keeping sibling `*_tests.blood` modules and `src/tests/` gives the fastest incremental rebuilds, avoids `unwired_export` false positives, and preserves single-target test filtering.

## Pi coding-agent test coverage

The [parity ledger](../packages/coding-agent/scripts/parity-ledger.json) maps upstream files to Blood modules. Its checker verifies file coverage and target existence. To check behavior, run the focused suites.

```bash
./test.sh blood test packages/coding-agent/src/core/tools/{read,truncate,bash}_tests.blood
./test.sh scripts/test-suite.sh coding-agent -k "CLI end of options"
```

The following cases come from [Pi's coding-agent tests](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/coding-agent/test).

| Pi test | Native coverage |
| --- | --- |
| `suite/regressions/7269-cli-end-of-options.test.ts` | `suite_prompt_tests.blood` checks that dash-prefixed prompts reach the session unchanged after `--` and `@file` still names an attachment. |
| `read-streaming.test.ts` | `read_tests.blood` compares streamed reads against whole-file selection for 12 inputs, 5 offsets and 4 limits (240 cases). Both paths use `truncate_head`. Separate assertions cover selected byte and line counts, continuation offsets, empty rows, UTF-8 boundaries and both output caps. BloodyPi sends text separately from truncation metadata and omits the duplicate `truncation.content` field. |
| `truncate-surrogates.test.ts` | `truncate_tests.blood` checks grep at and across the 500-unit cutoff. `property_fuzz_tests.blood` compares the retained prefix to Blood's UTF-16 codec. |
| `tools.test.ts` | `bash_tests.blood` checks line-only spills and the tail of a long line followed by a blank CRLF row. `truncate_tests.blood` covers blank rows and UTF-8 byte limits. |

## Test fixtures

`packages/coding-agent/fixtures/` holds real inputs shared by the test suites:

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
blood --db "$DB_DIR" test --fuzz 100 packages/coding-agent/src/tests/property_fuzz_tests.blood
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

## Test file layout map

### `packages/coding-agent` (`pi_coding_agent`)

| Test file | Primary tier | Scope |
| --- | --- | --- |
| `src/tests/adopt_tests.blood` | Pure / Store | Keybindings, `output_guard`, `crash_log`, `package_manager`, `doctor`, and CLI args |
| `src/tests/agent_tests.blood` | Agent / Loopback | `AgentSession`, turn streaming, tool dispatch, and print/JSON flows |
| `src/cli/cli_subcommand_tests.blood` | Pure / Store | `cli.*` subcommand parsing, routing, trust gating, `auth`, `mcp`, `models`, `config`, and `packages` |
| `src/tests/cli_tests.blood` | Pure / Store | CLI flag parsing, validation, and subcommand execution |
| `src/core/compaction/compaction_tests.blood` | Pure / Store | File-ops tracking, 2,000-char tool truncation, cut-point safety, compaction, and branch summary |
| `src/tests/core_tests.blood` | Pure / Store | Core session, settings, and helper behavior |
| `src/core/export_html/export_html_tests.blood` | Store / FS | Themes, `fixtures/assistant-message-with-thinking-code.json`, XSS escaping, ANSI SGR, diffs, sidebar, and UTF-8 `entry_preview` bounds (6 tests) |
| `src/tests/harness.blood` | Agent / Loopback | Shared zero-network `Harness` and `HarnessOptions` over `pi_ai.faux.FauxServer`, temp `cwd` and `agent_dir`, and `SessionRuntime` |
| `src/utils/linux_tests.blood` | Pure / Store | `utils/linux.blood` (`/proc/self/cwd`, clipboard/editor helpers, Omarchy themes) and XDG paths |
| `src/core/mcp/mcp_tests.blood` | Store / Agent | Trust gating, `std.Redacted` secrets, exposure overrides, persistent stdio, resources, and connecting namespaces |
| `src/core/schemas/schemas_tests.blood` | Pure / Store | Config schema validation (`validate_config_json`, `$ref`, `$defs`, `patternProperties`), runtime schema diagnostics, rendered metadata, committed `schemas/` drift guard, and `docs/models-configuration.md` drift guard (16 tests) |
| `src/core/model_tests.blood` | Pure / Store | `model_catalog`, `auth_guidance`, `model_defaults`, and `virtual_models` fallback routing |
| `src/tests/model_verify_tests.blood` | Formal / Property | `verify.Model` and `verify.Sut` `explore` plus `conform` for `SessionManager` and `LiveQueues`, and shrinking `verify.property` checks for `edit_diff` and `pi_schema` (4 tests) |
| `src/tests/parity_tests.blood` | Pure / Store | Upstream Pi parity for virtual models, usage totals, session ops, trust, and auth login/logout |
| `src/tests/property_fuzz_tests.blood` | Property / Fuzz | 5 seeded `std.Tape` properties (`session` v3 round-trip, `edit_diff`, UTF-8 `truncate`, `LfLineReader`, `validate_config_json`) plus 8-task `FileMutationQueue` concurrency check (6 tests) |
| `src/tests/regressions_config_tests.blood` | Store / FS | Config regressions including skill precedence, `fixtures/skills/`, `fixtures/skills-collision/`, `!cmd` auth, UTF-8 BOM stripping, and manifest arrays (8 tests) |
| `src/tests/regressions_session_tests.blood` | Agent / Loopback | Session and runtime regressions including `.Length` tool-call omission, thinking-level preservation, empty `.Stop` text, `session_info_changed`, symlinked discovery, and branch targets (12 tests) |
| `src/tests/regressions_tools_tests.blood` | Store / Agent | Tool regressions including `./` glob stripping, symlinked `find` dirs, wildcard allowlists/excludes, multi-op `edit`, `read`, `grep`, `ls`, `write`, and `path_utils` (10 tests) |
| `src/core/resources/resources_tests.blood` | Store / FS | Trust-gated skills, frontmatter/skill validation, collisions, prompt templates, themes, context files, and dynamic `<codemode>` system prompt (15 tests) |
| `src/modes/rpc/rpc_tests.blood` | Agent / Loopback | Strict LF framing, typed 35-command protocol parsing, and `SessionRuntime` RPC execution (12 tests) |
| `src/core/runtime/runtime_tests.blood` | Agent / Loopback | `CredentialService`, trust-gated `AgentServices`, dynamic `AgentToolHost`, and `SessionRuntime` lifecycle (11 tests) |
| `src/core/session/session_tests.blood` | Store / FS | JSONL v3 persistence, UUIDv4 filenames, branching, `codemode-store` isolation, all 11 entry kinds, v1 to v3 migration, session ops, and usage rollup (20 tests) |
| `src/core/settings/settings_tests.blood` | Pure / Store | Typed `settings.json` schema diagnostics and canonical ancestor-walk `ProjectTrustStore` (8 tests) |
| `src/tests/suite_compaction_tests.blood` | Agent / Loopback | Chained compaction file-ops, branch summary, thinking-level preservation across `branch_to`, and `fixtures/before-compaction.jsonl` and `fixtures/large-session.jsonl` (5 tests) |
| `src/tests/suite_prompt_tests.blood` | Agent / Loopback | Single and multi-turn prompts, CLI end-of-options handling, thinking deltas, 429 `Retry-After`, overflow compaction retry, tool allowlists, and print text/JSON |
| `src/tests/suite_queue_tests.blood` | Agent / Loopback | Mid-turn steering skip with synthetic error tool results, `follow_up` single `agent_settled`, and `one-at-a-time` vs `all` `DeliveryMode` (6 tests) |
| `src/tests/suite_runtime_tests.blood` | Agent / Loopback | Lifecycle and `reload_services`, `run_bash`, virtual model failover across two `FauxServer` instances, `bloodmode` branch store, and deferred `tool_search` activation (5 tests) |
| `src/modes/interactive/interactive_tests.blood` | Store / Agent | Trust-gated themes, session projections, and slash-command handlers on `SessionRuntime` (7 tests) |
| `src/core/tools/bash_tests.blood` | Agent / OS Process | Streaming `bash` execution, process-group kill, cancellation, and 1 MiB structured output spill |
| `src/core/tools/bloodmode/bloodmode_tests.blood` | Agent / Loopback | `bloodmode` codemode parity, `CatalogModelBridge`, branch store commit/rollback, MCP namespaces, and output rendering |
| `src/core/tools/edit_write_tests.blood` | Store / Concurrent | `edit_diff`, atomic multi-op `edit`, `write`, file-symlink target preservation, and concurrent `FileMutationQueue` serialization (8 tests) |
| `src/core/tools/foundation_tests.blood` | Pure / Concurrent | `result`, `context`, `path_utils`, `truncate`, `output_accumulator`, and `FileMutationQueue` |
| `src/core/tools/read_tests.blood` | Store / FS | Streaming text selection, continuation notices and truncation metadata |
| `src/core/tools/read_image_tests.blood` | Store / FS | Pure-Blood magic-byte sniffing, EXIF orientation, BMP conversion, Lanczos resizing, and streaming `read` |
| `src/core/tools/search_catalog_tests.blood` | Pure / Store | `ToolCatalog`, deferred `tool_search` activation, `grep`, `find`, and `ls` |
| `src/core/tools/truncate_tests.blood` | Pure | Grep character limits and Bash tail byte and line boundaries |
| `src/core/tools/tools_tests.blood` | Store / Agent | Built-in `ToolRegistry`, `BuiltinTool` dispatch, schema validation, and catalog wiring |

### `packages/bloodmode` (`pi_bloodmode`)

| Test file | Primary tier | Scope |
| --- | --- | --- |
| `src/codemode_parity_tests.blood` | Pure / Agent | `@options` parsing, `tools.*`, `text`/`image`/`console`/`return`/`exit`, `store`/`load`, `api(...)`, `models.*` max-4 concurrency, `WorkerGate` FIFO queue, and hard output caps |
| `src/bloodmode_runtime_tests.blood` | Store / Agent | Persistent actors, mailboxes, BM25 memory, guest Lua repair, detached `TaskRunner`, and sandbox builtins |
| `src/mesh_cas_tests.blood` | Store / FS | Atomic CAS `mesh_cas` persistence, tombstones, decisions, and stale-lock reaping |
| `src/index_db_tests.blood` | Store / FS | SQLite `IndexDb` WAL-mode CRUD for conversations, actors, mailboxes, memory notes, and decisions |
| `src/storage_kernel_tests.blood` | Pure | Linearizable CAS storage transition kernel and revision boundary tests |

### Other workspace packages

- `packages/ai/src/ai_tests.blood` and `packages/ai/src/oauth_tests.blood` cover request builders, SSE decoders, multi-type catalog loading, and loopback OAuth PKCE and device-code flows.
- `packages/mcp/src/mcp_pkg_tests.blood` covers persistent stdio child process reuse, HTTP transport with `std.Redacted` headers, protocol parsing, and MCP resource methods.
- `packages/agent/src/loop_tests.blood` and `packages/agent/src/agent_tests.blood` cover per-turn `ToolHost.specs()` refresh, `ToolResult.usage` rollup, cancellation, `LiveQueues`, `DeliveryMode`, and `Config.headers`.
- `packages/tui/src/{tui_tests,editor_tests,rich_tests}.blood` cover the differential renderer, kill-ring/undo editor, LaTeX, Mermaid, word-level diffs, and OkHSL themes.
- `packages/jobs/src/jobs_tests.blood`, `packages/repomap/src/{repomap_tests,repomap_math_tests,repomap_corpus_tests}.blood`, and `packages/review/src/{review_tests,review_parity_tests}.blood` cover domain conformance and mathematical/parity test suites.
- `packages/schema/src/schema_tests.blood`, `packages/telemetry/src/telemetry_tests.blood`, `packages/env/src/env_tests.blood`, `packages/durable/src/durable_tests.blood`, `packages/chord/src/chord_tests.blood`, and `packages/evals/src/evals_tests.blood` cover package unit and conformance tests.

## Assertion and isolation discipline

- Never wait with `sleep`. Wait on process exit, explicit condition/channel signals, or log patterns under a hard timeout (`timeout 900`).
- Keep credentials synthetic. Never read, print, or log real keys from `~/.bloodypi/agent/auth.json` or live environment variables in tests. Use `MemoryCredentialService` or isolated temp `BLOODYPI_AGENT_DIR` directories.
- Leave zero residue. Write all test artifacts under a per-test temp directory (`TempDir` or `mktemp -d /var/tmp/...`) and shut down child processes, `FauxServer`, and `McpRuntimeHandle` handles before returning.
- Assert whole outputs and work counts. Compare exact lists, structured JSON fields, call counts, and peak concurrency counts rather than loose substring checks or wall-clock timing thresholds.
