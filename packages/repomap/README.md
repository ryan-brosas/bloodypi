# pi_repomap

Native Blood 0.0.30 foveated repository map, multi-language symbol/route extractor, and certified heat-diffusion substrate mirroring `upstream-pi-fovea`.

## Directory layout

```text
packages/repomap/
  package.blood
  docs/                   Normative upstream-pi-fovea design & math specs
  src/
    lib.blood             Package root (`pi_repomap`)
    substrate.blood       Session-free substrate (`pi_repomap.substrate`)
    workspace.blood       Workspace roots/discovery facade (`pi_repomap.workspace`)
    verified/             Verified control, kernel, limb, and stream rules
      policy.blood        Unified verified policy facade (`pi_repomap.verified.policy`)
      control.blood       Disclosure, semaphore, capacity, lease, fit_step
      kernel.blood        Chebyshev basis step, work budget, CSR traversal, rounding
      limbs.blood         Single-limb u32 add/subtract cells
      streams.blood       Word-stream compare/add/sub/multiply_add/divide_small
    core/                 Core extraction, graph, diffusion, ops, and lifecycle modules
      anchors.blood       HTTP/file-route/RPC anchor extraction
      autosync.blood      Debounced dirty-path sync queue
      background.blood    Bounded background refresh budget tracker
      basins.blood        Conductance-cut implicit feature basins
      bend.blood          Graph bridge-path scoring
      build.blood         File discovery and graph assembly
      capture.blood       Mutation capture and hashing
      cochange.blood      Git co-change history and expectation residuals
      config.blood        Config defaults and budget clamping
      disclosure.blood    Disclosure policy wrapper
      discover.blood      Statistical route-rule discovery
      exact_heat.blood    Poisson-series exact interval heat solver
      exact_operator.blood Exact rational CSR transition operator
      exact_series.blood  Outward-rounded Bessel and exp(-t) series
      extract.blood       Multi-language symbol/import/call/literal extraction
      git.blood           Git probe and diff hunks
      graph.blood         Conductance graph assembly and import resolution
      heat.blood          CSR Chebyshev heat diffusion and Bessel evaluation
      heat_certificate.blood Bounded u32-interval certification and solving
      interval.blood      192-bit outward-rounded fixed-point intervals
      join.blood          Literal classification and placeholder normalization
      json_util.blood     Minimal JSON helpers
      normalization.blood Exact dyadic row normalization
      numerics.blood      Certified Bessel and host-sqrt enclosures
      ops.blood           sketch, focus, dwell, impact, bend, sync, status
      protocols.blood     .proto and .graphql protocol anchor extraction
      provenance.blood    Session mutation provenance journal
      render.blood        Token-budgeted foveated output renderer
      roots.blood         Execution roots and project discovery
      session.blood       Per-session focus vector and scope tracking
      source.blood        FileSource and pure-Blood SHA-1
      state.blood         Repository state orchestration
      sync.blood          Sync baseline evaluation
      temp_storage.blood  Cache and spill pruning policies
      types.blood         Shared graph, site, and snapshot fact types
      u32.blood           Unsigned base-2^32 arbitrary-precision arithmetic
  scripts/test/           Leaf test batch (unit, math, corpus, and seeded fuzz suites)
```

## Check, lint, and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-repomap-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/repomap/src
blood --db "$DB" test packages/repomap/scripts/test
blood --db "$DB" test --release packages/repomap/scripts/test
blood --db "$DB" test --fuzz 1000 packages/repomap/scripts/test/repomap_fuzz_tests.blood
```
