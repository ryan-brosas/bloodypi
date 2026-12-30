# Repository cartography (`pi_repomap`, `map` tool, `bloodypi map`)

`packages/repomap` (`pi_repomap`) provides a native Blood 0.0.26 repository map, multi-language symbol and route extractor, and certified heat-diffusion substrate. It compiles directly into `./bloodypi` with no external runtime.

## Architecture (`packages/repomap`)

- **First-class `.blood` and multi-language extraction (`extract`, `anchors`, `protocols`, `source`):** Extracts symbols, imports, calls, literals, and HTTP/RPC anchors from `.blood` files, TypeScript/JavaScript, Rust, Python, Go, C/C++, config manifests (`package.blood`, `workspace.blood`, JSON, YAML, TOML, INI, env), `.proto`, and `.graphql`.
- **Conductance graph and literal joins (`graph`, `join`, `build`, `discover`, `roots`):** Discovers files under workspace roots, resolves imports, bridges shared literals, and assembles an undirected weighted graph. `ExecutionRoots` maintains a recency-ordered working set (`1..=32` capacity) for multi-root sessions, with `bind`, `owner`, `snapshot`, and `restore`.
- **Heat diffusion, basins, and path bending (`heat`, `heat_certificate`, `exact_heat`, `basins`, `bend`):** Builds a Compressed Sparse Row (`Csr`) matrix, computes Chebyshev polynomial heat diffusion (`chebyshev_vectors`, `heat_field`, `forward_heat`), verifies bounds with u32-interval Poisson certificates, detects conductance-cut basins (`detect_basins`), and scores shortest-resistance bridge paths between seeds and targets (`bend_paths`, `ops.bend`).
- **Session-free substrate (`substrate`):** Exposes `SUBSTRATE_VERSION = 1`, `assemble_fact_graph`, `diffuse_mass`, `certify_diffusion`, and `solve_diffusion` for external consumers of immutable `SnapshotFacts`.
- **Operations, sync, and lifecycle (`ops`, `render`, `session`, `sync`, `autosync`, `background`, `temp_storage`, `config`):** Implements `sketch`, `focus`, `dwell`, `impact`, `bend`, `sync`, and `status` with foveated node disclosure and 4-chars/token budget fitting (`256..16000`). `RepomapSession` tracks per-session focus vectors, `observed_dirs`, and JSON `snapshot`/`restore` across multi-root scopes; `AutoSyncState` (`autosync`) debounces dirty-path mutations with epoch fencing; `BackgroundIndexer` (`background`) bounds per-tick refresh budgets and staleness checks; `temp_storage` (`prune_snapshots`, `default_cache_policy`, `default_spill_policy`) enforces deterministic TTL and quota pruning.

## Built-in `map` tool

The `map` tool is registered in `pi_coding_agent.core.tools.registry` and can be called directly by the model or from Lua inside `bloodmode` via `call_tool("map", ...)`.

Parameters:

- `mode`: `"sketch" | "focus" | "dwell" | "impact" | "sync" | "status"` (optional, defaults to `"sketch"`).
- `query`: Optional symbol, file, or route query string for `focus`.
- `targets`: Optional array of file or symbol target strings for `impact` or `dwell`.
- `file`: Optional single file or symbol target string for `dwell` or `impact`.
- `budget`: Optional token budget in `256..16000` (4 chars/token).
- `root`: Optional explicit project root relative to `cwd`.
- `depth`: Optional diffusion depth for `dwell`.

## CLI (`bloodypi map`)

Run repository cartography directly from the terminal with `bloodypi map`:

```bash
bloodypi map sketch [--root <dir>] [--budget <n>]
bloodypi map focus <query> [--root <dir>] [--budget <n>]
bloodypi map dwell [targets...] [--root <dir>] [--budget <n>]
bloodypi map impact <targets...> [--root <dir>] [--budget <n>]
bloodypi map sync [--root <dir>] [--budget <n>]
bloodypi map status [--root <dir>] [--budget <n>]
```

## Verification (`verify-repomap-e2e.py`)

Run the hermetic E2E suite (multi-language `.blood`/`.ts`/`.py`/`.rs` fixture + real BloodyPi repository checks) or add `--differential` to compare `sketch`, `focus`, and `impact` against `upstream-pi-fovea/cli.ts` when `bun` and `ast-grep` are available:

```bash
python3 ./.agents/skills/verify-bloodypi/scripts/verify-repomap-e2e.py --bin ./bloodypi
python3 ./.agents/skills/verify-bloodypi/scripts/verify-repomap-e2e.py --bin ./bloodypi --differential --json
```
