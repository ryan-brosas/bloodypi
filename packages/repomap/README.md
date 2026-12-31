# pi_repomap

Native Blood 0.0.26 foveated repository map, multi-language symbol/route extractor, and certified heat-diffusion substrate.

## Modules

- `pi_repomap.substrate` (`SUBSTRATE_VERSION = 1`): session-free fact graph assembly (`assemble_fact_graph`), column-mass heat diffusion (`diffuse_mass`), and bounded u32-interval certification (`certify_diffusion`, `solve_diffusion`).
- `pi_repomap.extract`, `pi_repomap.anchors`, `pi_repomap.protocols`: native `.blood`, TypeScript/JavaScript, Rust, Python, Go, C/C++, config, and `.proto`/`.graphql` extraction.
- `pi_repomap.graph`, `pi_repomap.join`, `pi_repomap.build`: conductance graph assembly, literal join bridges, and `walk`-based file discovery.
- `pi_repomap.heat`, `pi_repomap.heat_certificate`, `pi_repomap.basins`: CSR Chebyshev heat diffusion, exact Poisson interval certificates, and conductance-cut basin detection.
- `pi_repomap.ops`, `pi_repomap.render`, `pi_repomap.session`, `pi_repomap.sync`: `sketch`, `focus`, `dwell`, `impact`, `sync`, and `status` operations with 4-chars/token budget fitting (`256..16000`).

## Tests

Runtime sources under `src/` contain no tests. All tests live in the leaf `tests` batch under `packages/repomap/scripts/test/`:

- `scripts/test/repomap_tests.blood` — extraction, graph assembly, substrate validation, heat diffusion, basins, and ops budget tests.
- `scripts/test/repomap_math_tests.blood` — conserved heat, interval certificates, exact rational operators, basin separation, bend scoring, cochange, and policy/config tests.
- `scripts/test/repomap_corpus_tests.blood` — multi-language corpus extraction, import resolution, discovery, autosync, background, temp storage, roots, session, provenance, and ops tests.

## Check, lint, and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-repomap-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/repomap
blood --db "$DB" test packages/repomap/scripts/test
blood --db "$DB" test --release packages/repomap/scripts/test
```
