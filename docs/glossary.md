# Kiva naming glossary and context map

This reference defines the canonical naming map for rebranding BloodyPi to Kiva. The repository currently uses the `Current` column at commit `25fcb68`. Use this document as the single spec for the rename and for the CI naming guard that enforces it.

## Product and binary identity

| Concept | Current | Target | Notes |
|---|---|---|---|
| Product name | BloodyPi | Kiva | User-facing project and documentation name |
| Root workspace package | `bloodypi` | `kiva` | Root `package.blood` name |
| Root entrypoint | `pi_coding_agent.main` | `kivat.main` | Root `package.blood` entry |
| CLI binary | `./bloodypi` | `./kivat` | Installed to `~/.local/bin/kivat` by `scripts/install-linux.sh` |
| TUI visual motif | BloodyPi | Bloody Rose | Logo, help banner, and default theme branding |
| User config directory | `~/.bloodypi/` | `~/.kivat/` | Agent files live under `~/.kivat/agent/` |
| Project config directory | `.bloodypi/` | `.kivat/` | Project MCP config, trust, skills, and runtime state |
| Environment variable prefixes | `BLOODYPI_*`, `PI_*` | `KIVAT_*` | Clean cutover with no `BLOODYPI_*` or `PI_*` fallback after rename |

## Workspace packages and directories

Every workspace package directory matches its Blood package name 1:1 (except `packages/kivat/examples` -> `kivat_examples`). The bottom-up dependency order does not change:

```text
kiva_schema, kiva_telemetry, kiva_env
  -> kiva_ai, kiva_mcp
  -> kiva_agent
  -> kiva_tui
  -> doran, bloody_rose, dogga, garulu
  -> tatsulot, ixa
  -> kivat
  -> kiva_evals
```

| Layer | Current path | Current package | Target path | Target package | Role |
|---|---|---|---|---|---|
| Foundation | `packages/schema` | `pi_schema` | `packages/kiva_schema` | `kiva_schema` | JSON Schema validation without eval |
| Foundation | `packages/telemetry` | `pi_telemetry` | `packages/kiva_telemetry` | `kiva_telemetry` | Spans, metrics, and in-memory telemetry |
| Foundation | `packages/env` | `pi_env` | `packages/kiva_env` | `kiva_env` | Local filesystem listing, search, and process runner |
| Protocol | `packages/ai` | `pi_ai` | `packages/kiva_ai` | `kiva_ai` | Multi-provider LLM wire client, OAuth, catalog, and `FauxServer` |
| Protocol | `packages/mcp` | `pi_mcp` | `packages/kiva_mcp` | `kiva_mcp` | Persistent stdio and HTTP MCP client |
| Runtime | `packages/agent` | `pi_agent` | `packages/kiva_agent` | `kiva_agent` | Multi-turn tool-calling loop, `LiveQueues`, and events |
| UI | `packages/tui` | `pi_tui` | `packages/kiva_tui` | `kiva_tui` | Differential terminal UI and Bloody Rose themes |
| State | `packages/durable` | `pi_durable` | `packages/doran` | `doran` | Durable conversations, tasks, documents, and WAL |
| State | `packages/chord` | `pi_chord` | `packages/bloody_rose` | `bloody_rose` | Cross-process object host, registries, and contracts |
| Subsystem | `packages/jobs` | `pi_jobs` | `packages/dogga` | `dogga` | Detached background OS job runner and NDJSON supervisor |
| Subsystem | `packages/repomap` | `pi_repomap` | `packages/garulu` | `garulu` | Foveated repository map and Chebyshev heat diffusion |
| Subsystem | `packages/bloodmode` | `pi_bloodmode` | `packages/tatsulot` | `tatsulot` | Sandboxed Lua 5.1 codemode engine, CAS mesh, and SQLite index |
| Subsystem | `packages/review` | `pi_review` | `packages/ixa` | `ixa` | Structural diff review, metrics, and policy gate |
| App | `packages/coding-agent` | `pi_coding_agent` | `packages/kivat` | `kivat` | CLI binary, `SessionRuntime`, sessions, RPC, and built-in tools |
| Examples | `packages/coding-agent/examples` | `pi_coding_agent_examples` | `packages/kivat/examples` | `kivat_examples` | Runnable SDK and Lua examples |
| Verification | `packages/evals` | `pi_evals` | `packages/kiva_evals` | `kiva_evals` | Agent evaluation runner and report formatter |

Run this command from the repository root to list every declared `package.blood` name:

```bash
find . -maxdepth 4 -name package.blood -not -path './upstream-*' -exec grep -H '^[[:space:]]*name:' {} +
```

## Kiva lore vocabulary

Every lore term maps to one concrete engineering role.

| Term | Engineering role | Scope |
|---|---|---|
| `Kiva` | Product identity and prefix for core packages (`kiva_*`) | Product name, root package, 8 core packages |
| `Kivat` | Orchestrator CLI binary (`./kivat`), app package, config dir, and env prefix | `packages/kivat`, `~/.kivat/`, `.kivat/`, `KIVAT_*` |
| `Bloody Rose` | TUI visual motif and cross-process resonance host | `packages/bloody_rose`, TUI logo and themes |
| `Tatsulot` | Sandboxed Lua 5.1 codemode execution engine, CAS mesh, and SQLite index | `packages/tatsulot`, CLI `kivat tatsulot`, tool `tatsulot` |
| `Ixa` | Structural diff review and architectural policy gate | `packages/ixa`, CLI `kivat ixa`, tool `ixa` |
| `Dogga` | Detached background process supervision and 1 MiB ring spooler | `packages/dogga`, CLI `kivat dogga`, tool `dogga` |
| `Garulu` | Foveated repository cartography and heat-diffusion solver | `packages/garulu`, CLI `kivat garulu`, tool `garulu` |
| `Doran` | Durable WAL storage, tasks, signals, and replay state | `packages/doran` |
| `Fuestle` | Reserved for optional UX copy or slash command aliases | Do not rename `skills/`, `prompts/`, or `tool_search` |

## CLI subcommands, built-in tools, and internal types

File and search tools stay plain so models and scripts keep standard names. The four native subsystem tools and CLI subcommands adopt lore names.

| Category | Current name | Target name |
|---|---|---|
| File and search tools | `read`, `bash`, `edit`, `write`, `grep`, `find`, `ls`, `tool_search` | Unchanged |
| Codemode CLI and tool | `bloodmode` | `tatsulot` |
| Jobs CLI and tool | `jobs` | `dogga` |
| Repo map CLI and tool | `map` | `garulu` |
| Review CLI and tool | `review` | `ixa` |
| Skills and prompts dirs | `skills/`, `prompts/` | Unchanged |

Internal struct naming follows two rules:
- Rename `Bloodmode*` symbols to `Tatsulot*`: `BloodmodeSandbox` in `packages/tatsulot`, plus `BloodmodeHostContext`, `BloodmodeAction`, `BloodmodeCommonOpts`, `BloodmodeDispatchMode`, `BloodmodeSessionRequest`, `ParsedBloodmodeCall`, and `run_bloodmode` in `packages/kivat`. Keep `CodemodeHostBridge` in `packages/tatsulot`.
- Keep plain domain types inside `packages/ixa`, `packages/dogga`, `packages/garulu`, `packages/doran`, and `packages/bloody_rose` (`ReviewEngine`, `JobState`, `Graph`, `SnapshotFacts`, `WalStorage`, `ChordHost`).

## Environment variables, paths, and internal tags

Cut over all runtime environment variables from `BLOODYPI_*` and `PI_*` to `KIVAT_*` with no fallback.

| Current env var | Target env var |
|---|---|
| `BLOODYPI_AGENT_DIR` | `KIVAT_AGENT_DIR` |
| `BLOODYPI_CODING_AGENT_DIR` | `KIVAT_CODING_AGENT_DIR` |
| `BLOODYPI_SESSION_DIR` | `KIVAT_SESSION_DIR` |
| `BLOODYPI_CODING_AGENT_SESSION_DIR` | `KIVAT_CODING_AGENT_SESSION_DIR` |
| `BLOODYPI_CODEMODE_MAX_WORKERS` | `KIVAT_TATSULOT_MAX_WORKERS` |
| `BLOODYPI_BIN` | `KIVAT_BIN` |
| `PI_MODEL` | `KIVAT_MODEL` |
| `PI_PROVIDER` | `KIVAT_PROVIDER` |
| `PI_REASONING_LEVEL` | `KIVAT_REASONING_LEVEL` |
| `PI_SESSION_FILE` | `KIVAT_SESSION_FILE` |
| `PI_SESSION_ID` | `KIVAT_SESSION_ID` |
| `PI_TIMING` | `KIVAT_TIMING` |
| `PI_CODEMODE_MAX_WORKERS` | `KIVAT_TATSULOT_MAX_WORKERS` |
| `PI_REPOMAP_TURN_SYNC` | `KIVAT_GARULU_TURN_SYNC` |
| `PI_CODING_AGENT` | `KIVAT_AGENT` |
| `PI_FABRIC_*` | `KIVAT_FABRIC_*` |
| `PI_IMAGE_PROTOCOL` | `KIVAT_IMAGE_PROTOCOL` |
| `PI_TRUE_COLOR` | `KIVAT_TRUE_COLOR` |
| `PI_HYPERLINKS` | `KIVAT_HYPERLINKS` |

Run this command to regenerate the live `BLOODYPI_*` and `PI_*` env var inventory across Blood source files:

```bash
grep -rhoE --include='*.blood' '\b(BLOODYPI|PI)_[A-Z0-9_]*\b' packages/ | sort -u
```

Paths, internal format tags, and repo-local skills change as follows:

| Item | Current | Target |
|---|---|---|
| Agent home directory | `~/.bloodypi/agent` | `~/.kivat/agent` |
| XDG user directories | `~/.{config,local/share,local/state,cache}/bloodypi` (`packages/env/src/paths.blood`) | `~/.{config,local/share,local/state,cache}/kivat` |
| Project config directory | `.bloodypi/` | `.kivat/` |
| Legacy `.pi/` directory fallback | Read and ignored in `trust.blood`, `resources/lib.blood`, `build.blood`, `snapshot.blood` | Removed |
| Background job runtime store | `.bloodypi/runtime/jobs/` | `.kivat/runtime/dogga/` |
| Virtual model internal API tag | `"pi-virtual"` in `virtual_models.blood` | `"kiva-virtual"` |
| Review facts format tag | `"pi-review-facts-v1"` in `storage.blood` | `"ixa-facts-v1"` |
| Audit execution format tag | `"pi-fabric.execution"` in `packages/bloodmode/src/audit.blood` | `"kiva-fabric.execution"` |
| Durable entry and harness kinds | `"bloodypi.*"` in `packages/durable/src/{entries,harness}.blood` | `"kivat.*"` |
| Verification skill | `.agents/skills/verify-bloodypi/` | `.agents/skills/verify-kivat/` |
| Layout skill | `.agents/skills/coding-agent-layout/` | `.agents/skills/kivat-layout/` |

## Boundary allowlist

Do not rename items in this section during the cutover or reject them in the CI naming guard:

- External HTTP wire API identifiers in `packages/kiva_ai`: `"pi-messages"`, `"pi-image"`, `"pi-decision"`, and `"pi-gateway"`.
- Upstream read-only reference directories in the workspace: `upstream-pi/`, `upstream-pi-fabric/`, `upstream-jev-fabric/`, `upstream-pi-fovea/`, and `upstream-pi-contour/`.
- Frozen upstream regression fixtures under `packages/kivat/scripts/test/fixtures/` (such as `large-session.jsonl`).
- Historical upstream attribution in `THIRD_PARTY_NOTICES.md` and `CHANGELOG.md`.

## CI naming guard specification

After the rename lands, add a check script (such as `scripts/check-kiva-naming.py`) to `.github/workflows/ci.yml`. The script scans `packages/`, `scripts/`, `.github/`, `.agents/`, `docs/`, `AGENTS.md`, `README.md`, `package.blood`, and `workspace.blood`, excluding the boundary allowlist paths and strings above.

The check fails when any scanned file contains:
- A `pi_*` Blood package name or `namespace pi_*` declaration.
- A `PI_*` environment variable reference.
- A `.pi/` path lookup or ignore rule in source code.
- A `bloodypi` or `bloodmode` identifier outside historical docs (`CHANGELOG.md`, `THIRD_PARTY_NOTICES.md`).
- An unallowlisted `"pi-*"` internal format tag.

## Staged rename sequence

Execute the rename on a fresh branch off `main` (`25fcb68`) in five verifiable phases:

1. Rename bottom-layer and protocol packages (`kiva_schema`, `kiva_telemetry`, `kiva_env`, `kiva_ai`, `kiva_mcp`, `kiva_agent`, `kiva_tui`), update `workspace.blood` and imports, and run `blood check` and `blood test`.
2. Rename state and subsystem packages (`doran`, `bloody_rose`, `dogga`, `garulu`, `tatsulot`, `ixa`), rename `Bloodmode*` types to `Tatsulot*`, update `"pi-review-facts-v1"` to `"ixa-facts-v1"`, and run `blood check` and `blood test`.
3. Rename `packages/coding-agent` to `packages/kivat` (`kivat_examples` and `kiva_evals`), cut over CLI binary, subcommands, tools (`tatsulot`, `dogga`, `garulu`, `ixa`), `KIVAT_*` env vars, `.kivat/` paths, `"kiva-virtual"`, and Bloody Rose TUI branding, then run `blood check`, `blood lint`, `blood test`, and `blood test --release`.
4. Rename `.agents/skills/` (`verify-kivat`, `kivat-layout`), `scripts/install-linux.sh`, `.github/workflows/ci.yml`, and docs, then run all E2E, conformance, and PTY verification scripts against `./kivat`.
5. Add and run the CI naming guard script so zero stray `pi_*`, `PI_*`, `.pi/`, `bloodypi`, or `bloodmode` identifiers remain outside the boundary allowlist.
