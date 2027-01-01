# Development Process

Docs stay coupled to code. Every change to behavior, public APIs, CLI flags, or package layout updates the affected docs in the same change.

## Docs-with-Code Rules

1. **Same-change updates:** When adding, changing, or removing a public symbol, CLI flag, RPC command, or package boundary, update [docs/README.md](README.md), [docs/slices.md](slices.md), and [README.md](../README.md) in the same change.
2. **Plain-word grep:** Before finishing a behavior change, grep `README.md`, `AGENTS.md`, and `docs/` for plain-word descriptions of the old behavior (for example `"6 packages"`, `"$PWD"`, `"51/51"`), not just API symbol names. Stale prose rarely contains the renamed symbol.
3. **Symbol-not-line citations:** Cite files by path and symbol name (for example `packages/ai/src/models.blood` (`stream_cancellable`)), never by line numbers. Line numbers rot on every edit.
4. **Why, not history:** Comments and docs explain *why* a rule or invariant exists (cost, race, capability boundary). Do not record ticket IDs, session numbers, or review rounds in source or doc prose.
5. **Cold-reader check:** Re-read every modified file top to bottom before running final checks. If a reader has to jump around to follow it, reorder or simplify.

## Additive API Review

- **Prefer additive changes:** Adding a new function, variant, or optional field is low-risk. Changing an existing `pub` signature, `needs { ... }` capability set, or `fails { ... }` error union requires checking every downstream package caller.
- **Impact check:** Before modifying an exported API in `packages/schema`, `telemetry`, `env`, `ai`, `mcp`, `agent`, or `tui`, list the downstream packages that import it and update all callers in the same change.
- **No upward dependencies:** `pi_tui` must not import `pi_coding_agent`; `pi_agent` must not import `pi_tui` or `pi_coding_agent`; `pi_ai` and `pi_mcp` must not import `pi_agent`.

## Verification Gate

Before reporting work done (for code changes, run with `--db $(mktemp -d)` in shared worktrees):

```bash
blood check
blood lint
blood test
blood test --release
```

For CLI or binary footprint changes, also rebuild and smoke-test `./bloodypi`:

```bash
blood build pi_coding_agent.main --release -o ./bloodypi
./bloodypi --version
```
