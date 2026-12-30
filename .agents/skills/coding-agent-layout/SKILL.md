---
name: coding-agent-layout
description: >-
  Use when adding, moving, splitting, renaming, or auditing files under
  packages/coding-agent in BloodyPi, when the coding-agent src root looks
  cluttered, when a Blood namespace may not match its file path, or when
  mirroring the structure of upstream-pi/packages/coding-agent/src.
---

# coding-agent layout

`packages/coding-agent/src/` mirrors `upstream-pi/packages/coding-agent/src/`: one native module per upstream root file and one directory per supported area. The checker enforces everything below. Run it before and after any structural change.

## Package root invariant

`packages/coding-agent/` holds exactly `package.blood`, `README.md`, `src/`, `schemas/`, `scripts/`, `examples/`.

| Directory | Contents |
| --- | --- |
| `schemas/` | Generated `{keybindings,mcp,models,settings,theme}.schema.json` (mode `0644`, non-empty `$defs`). Regenerate with `scripts/generate-schemas.sh`, verify with `--check`. Never hand-edit. |
| `scripts/` | `generate-schemas.sh`, `generate-references.sh` (generates and drift-checks `docs/models-configuration.md`), `migrate-sessions.sh`, `parity-ledger.json`, `check-parity-ledger.py`, `verify-external-oracles.py`, `run-mcp-conformance.py`, `mcp-conformance-baseline.json`, `verify-sanitizers.sh` |
| `examples/` | Compiled Blood SDK example package (`package.blood`, `src/sdk_01_minimal.blood`..`sdk_14_bloodmode_mcp.blood`, `src/rpc_client.blood`), `bloodmode/*.lua` codemode scripts, shell samples, and `run-all.sh` |
| `scripts/test/` | Blood tests and helpers, including `suite/`, `suite/regressions/`, `session-manager/`, and `fixtures/` |

## Src root invariant

Keep `src/` runtime-only. Match Pi's seven root modules with `cli.blood`, `config.blood`, `index.blood`, `main.blood`, `migrations.blood`, `package_manager_cli.blood` and `rpc_entry.blood`. Use `cli/`, `core/`, `extensions/`, `modes/` and `utils/` for supported features. Record platform exclusions and cross-package implementations in the parity ledger. Run `python3 packages/coding-agent/scripts/check-parity-ledger.py --src` against the upstream checkout when changing mappings.

## Placement

| Kind of file | Location |
| --- | --- |
| Flag parser, subcommand router, one subcommand family per file (`schemas.blood` is the `schemas generate/check` subcommand) | `cli/` |
| Domain module (settings, trust, session, models, resources, secrets) | `core/` |
| Multi-file domain subsystem | `core/compaction/`, `extensions/mcp/`, `core/runtime/`, `core/schemas/`, `core/tools/` |
| JSON Schema builders for settings, models, keybindings, mcp, theme | `core/schemas/` |
| Built-in tools and shared tool core | `core/tools/` |
| The MCP client and deferred tool discovery | `extensions/mcp/`, `extensions/tool_search/` |
| The bloodmode tool (router `lib.blood`, `exec`, `output`, `models`, `store`, `mesh`, `memory`, `actors`, `tasks`) | `extensions/codemode/` |
| Print runner | `modes/print_mode.blood` |
| RPC framing, protocol, handler, loop | `modes/rpc/` |
| TUI bridge | `modes/interactive/` |
| Clipboard, frontmatter, image and Linux helpers | `utils/` |

## Tests

Put every coding-agent test and test helper under `packages/coding-agent/scripts/test/`. Use the root for individual `*_tests.blood` files, `suite/` for session suites and their harness, `suite/regressions/` for regressions, `session-manager/` for session storage and `fixtures/` for shared inputs. Keep `package.blood`'s test batch separate from the runtime batch.

Use `*_tests.blood` even for shared helpers like `suite/harness_tests.blood` so Blood lint recognizes test code. Preserve existing namespaces to keep filters stable. Use a runtime namespace or a `pi_coding_agent` namespace ending in the filename stem with or without `_tests`. Blood 0.0.26 lets files in the same namespace call private free functions by bare name. Private methods are file-local. Keep test doubles in the test batch.

## File rules

- Line 1 is a `//` comment stating what the file owns.
- Under `src/`, `namespace` follows the path. Root `cli.blood`, `main.blood` and `index.blood` use `pi_coding_agent`. A nested `<dir>/lib.blood` uses `pi_coding_agent.<dir>` and `<dir>/<name>.blood` uses `pi_coding_agent.<dir>.<name>`.
- One concept per file. Split when a second concept enters, not at a line count.
- No flat `bloodmode_*.blood` under `core/tools/`.
- No `TODO` or `FIXME`. No `api_key: Option<str>`; credentials are `std.Redacted<str>`.
- Cite files in docs by path and symbol, never by line number.

## Move or split files

1. Record `blood test --list packages/coding-agent` (the `listed=` count).
2. Move files with `mv`. No git commands that discard work.
3. For runtime moves, rewrite affected namespaces and references in one pass. Match longest prefixes first with a trailing `(?![A-Za-z0-9_])` so `session` never matches `session_ops`.
4. Update `packages/coding-agent/README.md`, `docs/docs.json` (zero orphans, zero slug collisions), and the `docs/*.md` path and symbol citations in the same change ([docs/process.md](../../../docs/process.md)).
5. Run the checks below. The `listed=` count must not drop.

## Verify

CI uses `--local` to validate the tree, documentation and ledger targets from a standalone checkout. Run the default check with `upstream-pi/` present to also catch missing or stale upstream entries.

```bash
python3 ./.agents/skills/coding-agent-layout/scripts/check-layout.py
python3 ./.agents/skills/coding-agent-layout/scripts/check-layout.py --full --bin ./bloodypi
python3 ./packages/coding-agent/scripts/run-mcp-conformance.py --bin ./bloodypi
python3 ./packages/coding-agent/scripts/verify-external-oracles.py --bin ./bloodypi
export TMPDIR=/var/tmp; DB=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/coding-agent packages/coding-agent/examples
blood --db "$DB" test --list packages/coding-agent
./test.sh scripts/test-suite.sh coding-agent
./test.sh scripts/test-suite.test.sh
```

[check-layout.py](./scripts/check-layout.py) runs fast (<1s) in default mode and exits 0 with `ok: coding-agent layout verified (...)` or exits 1 listing violations by rule:
- `0 package root`: exact top-level entries under `packages/coding-agent/`
- `1 src root` checks the runtime tree for misplaced tests and requires Blood tests in `scripts/test/`.
- `2 extension layout`: keep extension modules under `extensions/`
- `3 namespace` checks runtime paths and test namespaces.
- `4 line-1 comment`: line 1 is a `//` ownership comment
- `5 stubs and secrets`: no `TODO`/`FIXME` and no raw `api_key: Option<str>`
- `6 doc paths`: valid `docs/docs.json` navigation catalog (zero missing targets, zero duplicate roots/paths, zero orphaned `.md` pages in `docs/`, zero slug collisions), zero broken relative markdown links, and valid `packages/coding-agent/src/*` doc citations
- `7 schemas`: the five `schemas/*.schema.json` files exist with mode `0644`, parse as JSON objects, carry `$schema`, `$id`, `$comment`, and define non-empty `$defs`
- `8 parity ledger`: 100% file-level coverage in `scripts/parity-ledger.json` via `check-parity-ledger.py`
- `9 full gates` (`--full --bin ./bloodypi` only): executes `generate-schemas.sh --check`, `generate-references.sh --check`, and `examples/run-all.sh`

Release gates, PTY, sanitizers (`scripts/verify-sanitizers.sh`), and tools E2E are in [verify-bloodypi](../verify-bloodypi/SKILL.md). The test ladder is in [docs/testing.md](../../../docs/testing.md).
