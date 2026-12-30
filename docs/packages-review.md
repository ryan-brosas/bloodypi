# Structural review (`pi_review`, `review` tool, `bloodypi review`)

`packages/review` (`pi_review`) provides native Blood 0.0.26 structural diff review, verified policy gating, and multiscale graph diffusion exposure on top of `pi_repomap.substrate`. It compiles directly into `./bloodypi` with no external runtime.

## Architecture (`packages/review`)

- **Snapshot capture (`snapshot`):** Captures immutable `Before` and `After` repository snapshots for `Staged`, `WorkingTree`, and `Range` targets and records omitted files explicitly as `Omission` entries.
- **Structural metrics (`metrics`):** Extracts callables (`fn`, `pub fn`, `priv fn`, `test` in `.blood`, plus TypeScript/JavaScript, Rust, Python, and Go), cyclomatic complexity, decision counts, SLOC, token counts, clone hashes, verbose patterns, and `pi_repomap.extract` facts.
- **Model assembly (`model`):** Builds per-snapshot conductance graphs via `pi_repomap.substrate.assemble_fact_graph`, region totals (`region_of`), and exact-token clone groups.
- **Findings and exposure (`review`):** Computes deltas for `Complexity`, `Duplication`, `Verbosity`, `Coupling`, `Cycle` (Kosaraju import SCCs), and `Policy` (`BoundaryPolicy`), plus multiscale exposure via `pi_repomap.substrate.diffuse_mass`.
- **Verified runtime policy (`policy`):** Enforces bounded `budget`, `evidence`, `fit`, `lease`, `observer`, `prune`, `retention`, `snapshot_valid`, and `workers` state machines and `from -> to` architectural boundary rules (`matching_boundaries`).
- **Session engine and rendering (`engine`, `render`, `storage`, `hook`, `background`):** `ReviewEngine` caches immutable models and reports, verifies snapshot stability before returning, formats token-bounded text (`render_report`, `256..16000` tokens) or JSON (`render_json`, `schemaVersion: 1`), manages disposable cache storage (`TemporaryStorage`, `prune_entries`, checksummed `write_facts_envelope` / `read_facts_envelope` with corrupt JSON recovery and bounded `MAX_INDEX_ENTRIES = 4096`), supports SHA-256 signed pre-commit hooks (`install_hook`, `uninstall_hook`), and exposes the silent background observer state machine (`ObserverState`, `ScanLease` fencing via `pi_review.policy.lease_valid`, dirty-root priority, and round-robin backstop).

## Built-in `review` tool

The `review` tool is registered in `pi_coding_agent.core.tools.registry` and can be called directly by the model or from Lua inside `bloodmode` via `call_tool("review", ...)`.

Parameters:

- `target`: `"staged" | "working-tree" | "range"` (optional; defaults to `"staged"`, or `"range"` when `range` is set).
- `range`: Optional git range spec (for example `"HEAD~1..HEAD"`).
- `root`: Optional repository root relative to `cwd`.
- `budget`: Optional token budget in `256..16000` (defaults to `2500`).
- `max_findings`: Optional maximum finding count (defaults to `8`).
- `scales`: Optional array of diffusion scales in `[0, 64]` (defaults to `[0.5, 2.0, 8.0]`).
- `boundaries`: Optional array of `{ from, to, reason }` architectural boundary rules.
- `format`: `"markdown" | "json"` (optional; defaults to `"markdown"`).

## CLI (`bloodypi review`)

Run structural review directly from the terminal with `bloodypi review`:

```bash
bloodypi review --staged
bloodypi review --working-tree
bloodypi review --range HEAD~1..HEAD --json
bloodypi review --staged --root <dir> --budget 4000 --max-findings 12
bloodypi review --install-hook --policy policy.json
bloodypi review --uninstall-hook
```

Pre-commit hook management:

- `--install-hook` installs a SHA-256 signed `.git/hooks/pre-commit` script that runs `review --staged --checkpoint` (and `--policy <path>` when provided). Re-installing an identical configuration is idempotent; foreign hooks are never overwritten.
- `--uninstall-hook` verifies the `# pi-review managed pre-commit v1` marker and `# sha256:` signature before removing `.git/hooks/pre-commit`, refusing to delete foreign or modified hooks.

Storage lifecycle and retention (`storage`):

- `TemporaryStorage` stores disposable per-root `facts` and `checkpoint` files under `$TMPDIR/pi-review` (default limits: `128` files, `128 MiB`).
- `prune_entries` enforces `pi_review.policy.prune` and `pi_review.policy.retention` deterministically, preserving protected entries while evicting expired or oversized temp artifacts.
- `write_facts_envelope` / `read_facts_envelope` persist checksummed JSON (`pi-review-facts-v1`, capped at `MAX_INDEX_ENTRIES = 4096`), recovering cleanly from missing or corrupt files.

Exit codes:

- `0`: Review completed with zero blocking policy violations (or hook installed/uninstalled cleanly).
- `2`: Review completed with one or more blocking policy violations (`blockingFindings > 0`).
- `1`: Invalid arguments, git failure, foreign hook conflict, or analysis error.

## E2E Verification

Run the hermetic E2E suite (`.blood` complexity/duplication/cycle regressions, `--range HEAD~1..HEAD`, real pre-commit hook exit-2 blocking, `schemaVersion: 1`, and `--budget 512` ceiling):

```bash
python3 ./.agents/skills/verify-bloodypi/scripts/verify-review-e2e.py --bin ./bloodypi
```

Add `--differential` to also compare staged TypeScript metrics, finding categories, and exit codes against `contour`:

```bash
python3 ./.agents/skills/verify-bloodypi/scripts/verify-review-e2e.py --bin ./bloodypi --differential
```
