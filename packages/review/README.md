# pi_review

Native Blood 0.0.30 structural review, verified runtime policy gating, and multiscale graph diffusion exposure package built on `pi_repomap.substrate`.

## Modules

- `pi_review.types`: Core domain types (`Target`, `Snapshot`, `Comparison`, `Callable`, `FileAnalysis`, `Model`, `Finding`, `BoundaryPolicy`, `AnalysisOptions`, `ReviewReport`, `region_of`).
- `pi_review.policy`: 9 verified runtime policy state machines (`budget`, `evidence`, `fit`, `lease`, `observer`, `prune`, `retention`, `snapshot_valid`, `workers`) plus boundary policy matching (`in_prefix`, `matching_boundaries`).
- `pi_review.metrics`: First-class `.blood` structural analyzer (`fn` / `pub fn` / `priv fn` / `test` callables, cyclomatic complexity, decision points, SLOC, token count, clone hashes, verbose patterns) plus TS/JS, Rust, Python, Go support and `pi_repomap.extract` fact extraction.
- `pi_review.snapshot`: Immutable Git and working-tree snapshot capture for `Staged`, `WorkingTree`, and `Range` targets with explicit `Omission` reporting.
- `pi_review.model`: Snapshot model builder calling `pi_repomap.substrate.assemble_fact_graph`, computing totals, regions, and exact-token clone groups.
- `pi_review.review`: Finding collection (`Complexity`, `Duplication`, `Verbosity`, `Coupling`, `Cycle`, `Policy`), Kosaraju import SCC detection, and multiscale exposure via `pi_repomap.substrate.diffuse_mass`.
- `pi_review.engine`: Session-scoped `ReviewEngine` with bounded LRU caching and snapshot stability verification.
- `pi_review.render`: Token-bounded Markdown/text renderer (`render_report`) and JSON serializer (`render_json`).
- `pi_review.storage`: Disposable temporary storage with bounded retention and pruning.
- `pi_review.hook`: Optional SHA-256 signed pre-commit checkpoint hook installer/uninstaller.

## Tests

Runtime sources under `src/` contain no tests. All tests live in the leaf `tests` batch under `packages/review/scripts/test/`:

- `scripts/test/review_tests.blood` — unit and integration tests for policy truth tables, structural metrics, model assembly, diffusion exposure, bounded rendering, and end-to-end `ReviewEngine`.
- `scripts/test/review_parity_tests.blood` — parity test suite covering verified policy truth tables, multi-language metrics, clones, complexity/cycles/coupling, LRU cache, temporary storage, background observer, pre-commit hooks, and rendering.

## Check, lint, and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-review-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/review
blood --db "$DB" test packages/review/scripts/test
blood --db "$DB" test --release packages/review/scripts/test
```
