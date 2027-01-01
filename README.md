# BloodyPi

BloodyPi is a native Blood (`0.0.30`) port of [Pi](https://github.com/earendil-works/pi), a minimal, extensible coding agent.

It compiles to a single native ELF binary of about `19.8 MiB` on Linux x86-64 (`./bloodypi`) spanning all 15 workspace packages with no JavaScript runtime. It separates cwd-bound services (`AgentServices`) from live session state (`SessionRuntime`) behind algebraic `layer` boundaries (`CredentialService`, `FileMutationQueue`, `ToolCatalog`, `ModelBridge`, `WorkerGate`, `McpBridge`, `CodemodeHostBridge`), keeps secrets in `std.Redacted<str>`, and handles images in pure Blood via `image`. It supports interactive TUI mode (OkHSL themes, LaTeX math, Mermaid diagrams, word-level diffs, Kitty/iTerm2 images, kill-ring/undo editing, scrollbar drag, overlays, and slash commands `/login` through `/quit`), print mode (`-p`), JSON event streaming (`--mode json`), typed 35-command NDJSON RPC (`--mode rpc`), JSONL v3 sessions with UUIDv4 filenames and live dark/light HTML export (`--export`), trust-gated persistent stdio and HTTP MCP servers, deferred `tool_search`, the four native Fabric Runtime subsystems (`bloodmode` Lua 5.1 codemode with `@options`, `tools.*`, `models.*`, branch-scoped `store`/`load`, `api(...)`, worker queue, CAS mesh, and SQLite WAL index; `jobs`; `map`; and `review`), multi-type (`chat`, `image`, `classifier`) model catalogs with remote refresh and virtual model fallback routing, all 10 OAuth PKCE/device-code providers, and 8 LLM wire protocols (OpenAI Completions, OpenAI Responses, Anthropic Messages, Google Gemini, AWS Bedrock Converse + SigV4, `pi-messages`, `google-interactions`, and `mistral-conversations`).

## Quickstart

Requires the `blood` (`0.0.30`) toolchain.

Build and install on Linux (installs to `~/.local/bin/bloodypi` and runs diagnostics):

```bash
./scripts/install-linux.sh
```

Or build the release binary in the repository root:

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) build pi_coding_agent.main --release -o ./bloodypi
```

Verify the binary, run Linux and Omarchy diagnostics, and list authenticated models:

```bash
./bloodypi --version
./bloodypi --doctor
./bloodypi --list-models
```

Run interactively in a project directory, or run a single prompt non-interactively:

```bash
./bloodypi
./bloodypi --use-theme omarchy
./bloodypi -p "Summarize the repository layout"
./bloodypi --mode json -p "List files in src/"
```

Set a provider API key via environment variable (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`), authenticate via OAuth PKCE or device-code (`./bloodypi auth login <provider>` or `auth logout <provider>`), or configure custom and virtual providers in `models.json`.

## Omarchy and Linux-first alpha

BloodyPi targets Linux and [Omarchy](https://omarchy.org) desktops out of the box:

- **One-step install and diagnostics:** `./scripts/install-linux.sh` builds a stripped release binary, installs it to `${PREFIX:-$HOME/.local/bin}/bloodypi`, and runs `./bloodypi --doctor` to verify toolchain, environment, and `~/.bloodypi/agent` paths.
- **Kernel `/proc/self/cwd` resolution:** `resolve_cwd()` reads `/proc/self/cwd` via libc rather than trusting `$PWD`, so relative tool paths stay accurate when a parent process changes directories.
- **Wayland clipboard and OSC 52:** Copy and paste uses `wl-copy` and `wl-paste` on Wayland with OSC 52 terminal fallback.
- **External editor:** Opens `$EDITOR` or `omarchy-launch-editor` directly from the TUI.
- **Omarchy `colors.toml` theme sync:** Pass `--use-theme omarchy` (or `--use-theme catppuccin`) to sync TUI colors from your active Omarchy `colors.toml` palette.
- **Skill, prompt, and theme packs:** Manage git and local packs via `./bloodypi install <source> [-l|--local]`, `remove`, `list`, and `update`.

## Packages

BloodyPi is organized as a 15-package bottom-up workspace (`workspace.blood`):

| Package | Blood Module | Role | README |
|---|---|---|---|
| `packages/schema` | `pi_schema` | JSON Schema validation without eval | [README](packages/schema/README.md) |
| `packages/telemetry` | `pi_telemetry` | Vendor-neutral telemetry contracts and typed schemas | [README](packages/telemetry/README.md) |
| `packages/env` | `pi_env` | Local execution environment, file listing, and search | [README](packages/env/README.md) |
| `packages/ai` | `pi_ai` | Unified multi-provider LLM API (44 providers), output limits based on the current context after compaction, SSE decoders with provider stop reasons, all 10 OAuth PKCE/device-code providers, and multi-type (`chat`, `image`, `classifier`) catalog | [README](packages/ai/README.md) |
| `packages/mcp` | `pi_mcp` | Model Context Protocol client with paginated tool, resource and template discovery over persistent stdio and HTTP, version negotiation and redacted credentials | [Source map](packages/mcp/README.md#source-map) |
| `packages/agent` | `pi_agent` | Multi-turn execution, steering, cancellation, ordered tool results and usage accounting | [Source map](packages/agent/README.md#source-map) |
| `packages/tui` | `pi_tui` | Terminal UI with configurable shortcuts, dictionary word navigation, live slash arguments, undoable paste markers, queues, Unicode scrollback, Kitty images and rich tool cards | [Source map](packages/tui/README.md#source-map) · [Tests](packages/tui/README.md#regression-tests) |
| `packages/bloodmode` | `pi_bloodmode` | Native Lua 5.1 codemode execution engine (`@options`, `tools.*`, `models.*`, `store`/`load`, `api(...)`, `WorkerGate`), `mesh_cas`, `index_db`, `actors`, `memory`, `tasks`, and `bloodypi bloodmode` CLI | [README](packages/bloodmode/README.md) |
| `packages/jobs` | `pi_jobs` | Native job runner, 1 MiB stream spooler, state machine, watchdog, batch supervisor, built-in `jobs` tool, and `bloodypi jobs` CLI | [README](packages/jobs/README.md) |
| `packages/repomap` | `pi_repomap` | Native foveated repository map, first-class `.blood` and multi-language extractor, Chebyshev heat-diffusion `pi_repomap.substrate`, built-in `map` tool, and `bloodypi map` CLI | [README](packages/repomap/README.md) |
| `packages/review` | `pi_review` | Native structural review, verified policy gating, multiscale diffusion exposure, built-in `review` tool, and `bloodypi review` CLI | [README](packages/review/README.md) |
| `packages/durable` | `pi_durable` | Durable conversation, task, and document runtime | [README](packages/durable/README.md) |
| `packages/chord` | `pi_chord` | Cross-process object runtime, contracts, stores, and links | [README](packages/chord/README.md) |
| `packages/coding-agent` | `pi_coding_agent` | Interactive CLI, `AgentServices` and `SessionRuntime`, 12 built-in tools (`read`, `bash`, `edit`, `write`, `grep`, `find`, `ls`, `tool_search`, `bloodmode`, `jobs`, `map`, `review`), sessions, compaction, virtual models, 35-command RPC, and HTML export | [README](packages/coding-agent/README.md) |
| `packages/evals` | `pi_evals` | Agent evaluation harness | [README](packages/evals/README.md) |

See [docs/slices.md](docs/slices.md) for the vertical slice breakdown and carry-over ledger.

## Development and verification

The [coding-agent source map](packages/coding-agent/README.md#source-root) pairs Pi’s root modules with their native entry points. Tests and fixtures live under `packages/coding-agent/scripts/test/`.

Use Pi's test entry points from the repository root. The scripts run native Blood tests with a temporary home and database.

```bash
./test.sh
./test.sh blood test packages/agent/scripts/test
./test.sh blood test packages/mcp/scripts/test
./test.sh blood test packages/tui/scripts/test
./test.sh scripts/test-suite.sh coding-agent
./test.sh --release
```

The gate suite runs checks, lint, debug and release tests, and a release build. The PTY suite uses a built-in terminal emulator.

```bash
./.agents/skills/verify-bloodypi/scripts/verify-gates.sh
python3 ./.agents/skills/verify-bloodypi/scripts/verify-pty.py --bin ./bloodypi
```

Or run individual `blood` commands with isolated temp and database paths:

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check
blood --db "$DB_DIR" lint
blood --db "$DB_DIR" test
blood --db "$DB_DIR" test --release
blood --db "$DB_DIR" build pi_coding_agent.main --release -o ./bloodypi
```

See [docs/testing.md](docs/testing.md) for the real-runtime test ladder and package test map, [.agents/skills/verify-bloodypi/SKILL.md](.agents/skills/verify-bloodypi/SKILL.md) for the verification checklist, and [CONTRIBUTING.md](CONTRIBUTING.md) for contributor rules.

## Benchmarks (`./bloodypi` vs `pi` and `contour`)

Measured on Linux (`316dab9`, stripped ELF vs `pi` `1.12.0` and `contour` `0.5.2` on `bun` `1.4.0`, 10 alternating A/B runs with 0 errors and 5 PTY startup runs; see [docs/benchmarks.md](docs/benchmarks.md)):

| Metric | `./bloodypi` | Baseline (`pi` / `contour` on `bun`) | Ratio |
|---|---|---|---|
| Binary / runtime footprint | `12.31 MiB` (`12,907,048 B`) | `77.02 MiB` (`bun` runtime alone) | `6.3x` smaller |
| `--version` latency (median) | `1.29 ms` | `252.91 ms` (`pi`) | `196.1x` faster |
| `--help` latency (median) | `1.52 ms` | `1,503.02 ms` (`pi`) | `988.8x` faster |
| `--version` peak RSS (median) | `15,740 KiB` | `125,928 KiB` (`pi`) | `8.0x` lower |
| `--help` peak RSS (median) | `15,740 KiB` | `345,150 KiB` (`pi`) | `21.9x` lower |
| PTY first-byte (`--no-session`, median) | `6.8 ms` | `1,483.5 ms` (`pi`) | `218.2x` faster |
| `review --staged --json` (median) | `20.49 ms` (`15,740 KiB`) | `361.57 ms` (`109,394 KiB`, `contour`) | `17.6x` faster |
| `bloodmode eval` (Lua tool call) | `1.50 ms` (`15,996 KiB`) | Native built-in | `0` errors |
| `jobs` full lifecycle (`start`+`wait`+`tail`+`close`) | `18.71 ms` (`15,996 KiB`) | Native built-in | `0` errors |
| `map sketch --budget 2000` (BloodyPi repo) | `174.99 ms` (`32,858 KiB`) | Native built-in | `0` errors |

## Permissions and containerization

BloodyPi runs with the OS permissions of the launching user and process. Blood's `workspace.blood` capability grants (`.Fs`, `.Net`) govern compile-time package access, not OS sandboxing of subprocesses spawned by the `bash` tool. Run `./bloodypi` inside a container or VM when stronger isolation is required. See [SECURITY.md](SECURITY.md) for the full security policy.

## User guides and project docs

- [docs/README.md](docs/README.md): Task-routed documentation hub.
- [docs/cli-and-tui.md](docs/cli-and-tui.md): CLI flags, subcommands, built-in tools, modes, slash commands, editor shortcuts, overlays, and easter eggs.
- [docs/providers-and-models.md](docs/providers-and-models.md): API keys, all 10 OAuth providers, `auth_guidance`, multi-type `ModelCatalog`, `models-store.json`, `models.json`, virtual models, and flagship defaults.
- [docs/themes-and-keybindings.md](docs/themes-and-keybindings.md): OkHSL themes, custom JSON themes, Omarchy sync, `keybindings.json`, and `settings.json`.
- [docs/sessions-and-rpc.md](docs/sessions-and-rpc.md): JSONL v3 sessions, `/tree`, branching, compaction, HTML export, and 35-command `--mode rpc`.
- [docs/packages-mcp-codemode.md](docs/packages-mcp-codemode.md): Package manager, skills, prompts, trust-gated persistent MCP servers, deferred `tool_search`, native `bloodmode` codemode runtime, CAS mesh, SQLite index, and project trust.
- [docs/packages-jobs.md](docs/packages-jobs.md): Native `pi_jobs` runner, stream spooler, built-in `jobs` tool, and `bloodypi jobs` CLI.
- [docs/packages-repomap.md](docs/packages-repomap.md): Native `pi_repomap` repository cartography, `.blood` extraction, heat-diffusion `pi_repomap.substrate`, built-in `map` tool, and `bloodypi map` CLI.
- [docs/packages-review.md](docs/packages-review.md): Native `pi_review` structural review, verified policy gating, diffusion exposure, built-in `review` tool, and `bloodypi review` CLI.
- [docs/testing.md](docs/testing.md): Real-runtime test ladder, package test map, and verification gates.
- [CHANGELOG.md](CHANGELOG.md): Release history and notable changes.
- [CONTRIBUTING.md](CONTRIBUTING.md): Contributor guidelines and verification gates.
- [SECURITY.md](SECURITY.md): Security policy, credential handling, and vulnerability reporting.
- [AGENTS.md](AGENTS.md): Operational rules for Blood `0.0.30`, build/test commands, and git safety.
- [docs/process.md](docs/process.md): Docs-with-code maintenance and API review rules.
- [docs/slices.md](docs/slices.md): Vertical slice map and carry-over ledger.
- [docs/benchmarks.md](docs/benchmarks.md): Reproducible benchmark methodology and results.
- [LICENSE](LICENSE): MIT License.
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md): Attribution for Pi and Blood.
