# BloodyPi

BloodyPi is a native Blood (`0.0.26`) port of [Pi](https://github.com/earendil-works/pi), a minimal, extensible coding agent harness.

It compiles to a single `5.2 MiB` native ELF binary (`./bloodypi`) with no JavaScript runtime, supporting interactive TUI mode with full slash commands (`/login`..`/quit`), non-interactive print mode (`-p`), JSON event streaming (`--mode json`), JSON-RPC (`--mode rpc`), session persistence and HTML export, MCP tool servers, sandboxed Lua 5.1 `codemode` execution (`execute_lua`), the full upstream model catalog (`catalog_generated.blood`), image & classifier APIs, all 10 OAuth PKCE/device-code providers, and built-in LLM wire protocols (OpenAI Completions, OpenAI Responses, Anthropic Messages, Google Gemini, AWS Bedrock Converse + SigV4, `pi-messages`, `google-interactions`, and `mistral-conversations`).

## Quickstart

Requires the `blood` (`0.0.26`) toolchain.

Build and install on Linux (installs to `~/.local/bin/bloodypi` and runs diagnostics):

```bash
./scripts/install-linux.sh
```

Or build the release binary in the repository root:

```bash
blood build pi_coding_agent.main --release -o ./bloodypi
```

Verify the binary, run Linux/Omarchy diagnostics, and list available models:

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

Set a provider API key via environment variable (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`), authenticate via OAuth PKCE / device-code (`./bloodypi auth login <provider>` or `auth logout <provider>`), or configure custom/virtual providers in `models.json`.

## Omarchy / Linux-First Alpha

BloodyPi targets Linux and [Omarchy](https://omarchy.org) desktops out of the box:

- **One-step install & diagnostics:** `./scripts/install-linux.sh` builds a stripped release binary, installs it to `${PREFIX:-$HOME/.local/bin}/bloodypi`, and runs `./bloodypi --doctor` to verify toolchain, environment, and `~/.pi/agent` paths.
- **Kernel `/proc/self/cwd` resolution:** `resolve_cwd()` reads `/proc/self/cwd` via libc rather than trusting `$PWD`, so relative tool paths stay accurate even when a parent process changes directories.
- **Wayland clipboard & OSC 52:** Copy/paste uses `wl-copy` / `wl-paste` on Wayland with OSC 52 terminal fallback.
- **External editor:** Opens `$EDITOR` or `omarchy-launch-editor` directly from the TUI.
- **Omarchy `colors.toml` theme sync:** Pass `--use-theme omarchy` (or `--use-theme catppuccin`) to sync TUI colors from your active Omarchy `colors.toml` palette.
- **Skill, prompt, and theme packs:** Manage git and local packs via `./bloodypi install <source> [-l|--local]`, `remove`, `list`, and `update`.

## Packages

BloodyPi mirrors the 12-package monorepo layout of `upstream-pi/packages/*`:

| Package | Blood Module | Role | Status |
|---|---|---|---|
| `packages/schema` | `pi_schema` | JSON Schema validation without eval | Implemented |
| `packages/telemetry` | `pi_telemetry` | Vendor-neutral telemetry contracts and typed schemas | Implemented |
| `packages/env` | `pi_env` | Local execution environment, file listing, and search | Implemented |
| `packages/ai` | `pi_ai` | Unified multi-provider LLM API (OpenAI, Anthropic, Google, Bedrock Converse + SigV4, `pi-messages`, `google-interactions`, `mistral-conversations`, `openrouter-chat-images`, `system-one` classifiers), SSE decoders, all 10 OAuth PKCE/device-code providers, full model catalog (`catalog_generated.blood`) | Implemented |
| `packages/mcp` | `pi_mcp` | Standalone Model Context Protocol client | Implemented |
| `packages/agent` | `pi_agent` | Agent loop, tool dispatch, and event types | Implemented |
| `packages/tui` | `pi_tui` | Terminal UI with differential rendering, themes, full slash commands (`/login`..`/quit`), and overlays | Implemented |
| `packages/codemode` | `pi_codemode` | Sandboxed Lua 5.1 tool-calling execution (`execute_lua`) | Implemented |
| `packages/durable` | `pi_durable` | Durable conversation, task, and document runtime | Implemented |
| `packages/chord` | `pi_chord` | Cross-process object runtime, contracts, stores, and links | Implemented |
| `packages/coding-agent` | `pi_coding_agent` | Interactive CLI, built-in tools (`read`, `bash`, `edit`, `write`, `grep`, `find`, `ls`), sessions, virtual models, usage totals, project trust, RPC, HTML export | Implemented |
| `packages/evals` | `pi_evals` | Agent evaluation harness | Implemented |

See [docs/slices.md](docs/slices.md) for the vertical slice breakdown and carry-over ledger.

## Development

```bash
blood check                                              # Type and capability check all workspace packages
blood lint                                               # Run Blood linter
blood test                                               # Run test suite (debug)
blood test --release                                     # Run test suite (release)
blood build pi_coding_agent.main --release -o ./bloodypi # Build release binary
```

When multiple agents run `blood` in the same worktree, pass `--db $(mktemp -d)` to avoid database lock contention.

## Benchmarks (`./bloodypi` vs `pi`)

Measured on Linux (32 cores, 15 alternating A/B runs, 0 errors; see [docs/benchmarks.md](docs/benchmarks.md)):

| Metric | `./bloodypi` | `pi` (Bun bundle) | Ratio |
|---|---|---|---|
| Footprint | `5.17 MiB` (`5,425,592 B`) | `86.93 MiB` (`91,148,672 B`) | `16.8x` smaller |
| `--version` latency (median) | `1.08 ms` | `188.06 ms` | `174.9x` faster |
| `--help` latency (median) | `1.43 ms` | `1537.49 ms` | `1078.7x` faster |
| `--list-models` latency (median) | `2.33 ms` | `1220.94 ms` | `524.0x` faster |
| `--version` peak RSS | `11.26 MiB` (`11,528 KiB`) | `124.26 MiB` (`127,244 KiB`) | `11.0x` lower |
| `--list-models` peak RSS | `11.52 MiB` (`11,800 KiB`) | `338.54 MiB` (`346,664 KiB`) | `29.4x` lower |

## Permissions and Containerization

Like upstream Pi, BloodyPi runs with the OS permissions of the launching user and process. Blood's `workspace.blood` capability grants (`Fs`, `Net`) govern compile-time package access, not OS sandboxing of subprocesses spawned by the `bash` tool. Run `./bloodypi` inside a container or VM when stronger isolation is required.

## Contributing and Docs

- [CHANGELOG.md](CHANGELOG.md) — Release history and notable changes.
- [AGENTS.md](AGENTS.md) — Operational rules for Blood 0.0.26, build/test commands, and git safety.
- [docs/README.md](docs/README.md) — Task-routed documentation hub.
- [docs/process.md](docs/process.md) — Docs-with-code maintenance and API review rules.
- [docs/slices.md](docs/slices.md) — Vertical slice map and carry-over ledger.
- [docs/benchmarks.md](docs/benchmarks.md) — Reproducible benchmark methodology and results.
- [LICENSE](LICENSE) — MIT License.
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — Attribution for Pi and Blood.
