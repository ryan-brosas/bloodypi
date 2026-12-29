# Repository cartography (`pi_repomap`, `map` tool, `bloodypi map`)

`packages/repomap` (`pi_repomap`) provides a native Blood 0.0.26 repository map, multi-language symbol and route extractor, and certified heat-diffusion substrate. It compiles directly into `./bloodypi` with no external runtime.

## Architecture (`packages/repomap`)

- **First-class `.blood` and multi-language extraction (`extract`, `anchors`, `protocols`, `source`):** Extracts symbols, imports, calls, literals, and HTTP/RPC anchors from `.blood` files, TypeScript/JavaScript, Rust, Python, Go, C/C++, config manifests (`package.blood`, `workspace.blood`, JSON, YAML, TOML, INI, env), `.proto`, and `.graphql`.
- **Conductance graph and literal joins (`graph`, `join`, `build`, `discover`, `roots`):** Discovers files under workspace roots, resolves imports, bridges shared literals, and assembles an undirected weighted graph.
- **Heat diffusion and basin detection (`heat`, `heat_certificate`, `exact_heat`, `basins`):** Builds a Compressed Sparse Row (`Csr`) matrix, computes Chebyshev polynomial heat diffusion (`chebyshev_vectors`, `heat_field`, `forward_heat`), verifies bounds with u32-interval Poisson certificates, and detects conductance-cut basins (`detect_basins`).
- **Session-free substrate (`substrate`):** Exposes `SUBSTRATE_VERSION = 1`, `assemble_fact_graph`, `diffuse_mass`, `certify_diffusion`, and `solve_diffusion` for external consumers of immutable `SnapshotFacts`.
- **Operations and budget rendering (`ops`, `render`, `session`, `sync`, `config`):** Implements `sketch`, `focus`, `dwell`, `impact`, `sync`, and `status` with foveated node disclosure and 4-chars/token budget fitting (`256..16000`).

## Built-in `map` tool

The `map` tool is registered in `pi_coding_agent.tools.registry` and can be called directly by the model or from Lua inside `bloodmode` via `call_tool("map", ...)`.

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
