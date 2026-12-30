# Structural review (`pi_review`, `review` tool, `bloodypi review`)

`packages/review` (`pi_review`) provides native Blood 0.0.26 structural diff review, verified policy gating, and multiscale graph diffusion exposure on top of `pi_repomap.substrate`. It compiles directly into `./bloodypi` with no external runtime.

## Architecture (`packages/review`)

- **Snapshot capture (`snapshot`):** Captures immutable `Before` and `After` repository snapshots for `Staged`, `WorkingTree`, and `Range` targets and records omitted files explicitly as `Omission` entries.
- **Structural metrics (`metrics`):** Extracts callables (`fn`, `pub fn`, `priv fn`, `test` in `.blood`, plus TypeScript/JavaScript, Rust, Python, and Go), cyclomatic complexity, decision counts, SLOC, token counts, clone hashes, verbose patterns, and `pi_repomap.extract` facts.
- **Model assembly (`model`):** Builds per-snapshot conductance graphs via `pi_repomap.substrate.assemble_fact_graph`, region totals (`region_of`), and exact-token clone groups.
- **Findings and exposure (`review`):** Computes deltas for `Complexity`, `Duplication`, `Verbosity`, `Coupling`, `Cycle` (Kosaraju import SCCs), and `Policy` (`BoundaryPolicy`), plus multiscale exposure via `pi_repomap.substrate.diffuse_mass`.
- **Verified runtime policy (`policy`):** Enforces bounded `budget`, `evidence`, `fit`, `lease`, `observer`, `prune`, `retention`, `snapshot_valid`, and `workers` state machines and `from -> to` architectural boundary rules (`matching_boundaries`).
- **Session engine and rendering (`engine`, `render`, `storage`, `hook`):** `ReviewEngine` caches immutable models and reports, verifies snapshot stability before returning, formats token-bounded text (`render_report`, `256..16000` tokens) or JSON (`render_json`, `schemaVersion: 1`), manages disposable cache storage, and supports SHA-256 signed pre-commit hooks.

## Built-in `review` tool

The `review` tool is registered in `pi_coding_agent.tools.registry` and can be called directly by the model or from Lua inside `bloodmode` via `call_tool("review", ...)`.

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
```

Exit codes:

- `0`: Review completed with zero blocking policy violations.
- `2`: Review completed with one or more blocking policy violations (`blockingFindings > 0`).
- `1`: Invalid arguments, git failure, or analysis error.
