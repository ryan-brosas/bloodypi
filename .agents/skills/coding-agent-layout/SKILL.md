---
name: coding-agent-layout
description: >-
  Use when adding, moving, splitting, renaming, or auditing files under
  packages/coding-agent in BloodyPi, when the coding-agent src root looks
  cluttered, when a Blood namespace may not match its file path, or when
  mirroring the structure of upstream-pi/packages/coding-agent/src.
---

# coding-agent layout

`packages/coding-agent/src/` mirrors `upstream-pi/packages/coding-agent/src/`: a near-empty root and one directory per concept. The checker enforces everything below. Run it before and after any structural change.

## Package root invariant

`packages/coding-agent/` holds exactly `package.blood`, `README.md`, `src/`, `schemas/`, `scripts/`, `examples/`, `fixtures/`.

| Directory | Contents |
| --- | --- |
| `schemas/` | Generated `{keybindings,mcp,models,settings,theme}.schema.json` (mode `0644`, non-empty `$defs`). Regenerate with `scripts/generate-schemas.sh`, verify with `--check`. Never hand-edit. |
| `scripts/` | `generate-schemas.sh`, `generate-references.sh` (generates and drift-checks `docs/models-configuration.md`), `migrate-sessions.sh`, `parity-ledger.json`, `check-parity-ledger.py`, `verify-external-oracles.py`, `run-mcp-conformance.py`, `mcp-conformance-baseline.json`, `verify-sanitizers.sh` |
| `examples/` | Compiled Blood SDK example package (`package.blood`, `src/sdk_01_minimal.blood`..`sdk_14_bloodmode_mcp.blood`, `src/rpc_client.blood`), `bloodmode/*.lua` codemode scripts, shell samples, and `run-all.sh` |
| `fixtures/` | Copied upstream session, message, and Agent Skills test fixtures (`before-compaction.jsonl`, `large-session.jsonl`, `assistant-message-with-thinking-code.json`, `skills/`, `skills-collision/`) |

## Src root invariant

`src/` holds exactly `lib.blood`, `main.blood`, `cli/`, `core/`, `modes/`, `utils/`, `tests/`. Anything else at the root is wrong. Move it.

## Placement

| Kind of file | Location |
| --- | --- |
| Flag parser, subcommand router, one subcommand family per file (`schemas.blood` is the `schemas generate/check` subcommand) | `cli/` |
| Domain module (settings, trust, session, models, resources, secrets) and its sibling `*_tests.blood` | `core/` |
| Multi-file domain subsystem | `core/compaction/`, `core/mcp/`, `core/runtime/`, `core/schemas/`, `core/tools/` |
| JSON Schema builders for settings, models, keybindings, mcp, theme | `core/schemas/` |
| Built-in tools and shared tool core | `core/tools/` |
| The bloodmode tool (router `lib.blood`, `exec`, `output`, `models`, `store`, `mesh`, `memory`, `actors`, `tasks`) | `core/tools/bloodmode/` |
| Print runner | `modes/print_mode.blood` |
| RPC framing, protocol, handler, loop | `modes/rpc/` |
| TUI bridge | `modes/interactive/` |
| OS and platform helpers | `utils/` |
| Suites that span several modules | `tests/` |

A test file sits beside the module it covers. Use `tests/` only when no single module owns it.

## File rules

- Line 1 is a `//` comment stating what the file owns.
- The `namespace` equals the path: `main.blood` and root `lib.blood` are `pi_coding_agent`; `<dir>/lib.blood` is `pi_coding_agent.<dir>`; `<dir>/<name>.blood` is `pi_coding_agent.<dir>.<name>`.
- One concept per file. Split when a second concept enters, not at a line count.
- No flat `bloodmode_*.blood` under `core/tools/`.
- No `TODO` or `FIXME`. No `api_key: Option<str>`; credentials are `std.Redacted<str>`.
- Cite files in docs by path and symbol, never by line number.

## Move or split files

1. Record `blood test --list packages/coding-agent` (the `listed=` count).
2. Move files with `mv`. No git commands that discard work.
3. Rewrite every `namespace` and `pi_coding_agent.*` reference in one pass: a single regex over all old prefixes, longest prefix first, with a trailing `(?![A-Za-z0-9_])` so `session` never matches `session_ops`.
4. Update `packages/coding-agent/README.md`, `docs/docs.json` (zero orphans, zero slug collisions), and the `docs/*.md` path and symbol citations in the same change ([docs/process.md](../../../docs/process.md)).
5. Run the checks below. The `listed=` count must not drop.

## Verify

```bash
python3 ./.agents/skills/coding-agent-layout/scripts/check-layout.py
python3 ./.agents/skills/coding-agent-layout/scripts/check-layout.py --full --bin ./bloodypi
python3 ./packages/coding-agent/scripts/run-mcp-conformance.py --bin ./bloodypi
python3 ./packages/coding-agent/scripts/verify-external-oracles.py --bin ./bloodypi
export TMPDIR=/var/tmp; DB=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/coding-agent packages/coding-agent/examples
blood --db "$DB" test --list packages/coding-agent
blood --db "$DB" test packages/coding-agent
```

[check-layout.py](./scripts/check-layout.py) runs fast (<1s) in default mode and exits 0 with `ok: coding-agent layout verified (...)` or exits 1 listing violations by rule:
- `0 package root`: exact top-level entries under `packages/coding-agent/`
- `1 src root`: exact top-level entries under `packages/coding-agent/src/`
- `2 flat bloodmode`: no `bloodmode_*.blood` under `core/tools/`
- `3 namespace`: every `.blood` file's `namespace` matches its path
- `4 line-1 comment`: line 1 is a `//` ownership comment
- `5 stubs and secrets`: no `TODO`/`FIXME` and no raw `api_key: Option<str>`
- `6 doc paths`: valid `docs/docs.json` navigation catalog (zero missing targets, zero duplicate roots/paths, zero orphaned `.md` pages in `docs/`, zero slug collisions), zero broken relative markdown links, and valid `packages/coding-agent/src/*` doc citations
- `7 schemas`: the five `schemas/*.schema.json` files exist with mode `0644`, parse as JSON objects, carry `$schema`, `$id`, `$comment`, and define non-empty `$defs`
- `8 parity ledger`: 100% file-level coverage in `scripts/parity-ledger.json` via `check-parity-ledger.py`
- `9 full gates` (`--full --bin ./bloodypi` only): executes `generate-schemas.sh --check`, `generate-references.sh --check`, and `examples/run-all.sh`

Release gates, PTY, sanitizers (`scripts/verify-sanitizers.sh`), and tools E2E are in [verify-bloodypi](../verify-bloodypi/SKILL.md). The test ladder is in [docs/testing.md](../../../docs/testing.md).
