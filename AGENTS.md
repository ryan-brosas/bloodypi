# Development Rules

## Project direction

BloodyPi is a rewrite of Pi’s coding agent and its supporting packages in native Blood 0.0.26.

1. **Match Pi first.** Use the corresponding upstream Pi package as the reference for behavior and layout. Implement the behavior in Blood and port its regression tests to the package’s `scripts/test/` directory.
2. **Build on that behavior.** Once tests cover the relevant Pi behavior, extend BloodyPi where it adds value. Future priorities include Codex plugin support and improved OpenAI integration. Document and test any intentional differences from Pi.

## Start here

**Invoke [`$blood`](.agents/skills/blood/SKILL.md) first for development.** Read its language and testing guidance before editing Blood code or manifests. Keep runtime behavior and regression tests in Blood.

**Use `$poteto-mode` (Poteto Mode) in every BloodyPi session.** This standing request applies to the main agent and every sub-agent, including documentation and review tasks. Read the skill at the path in the workspace instructions or at `~/.codex/skills/engineering/poteto-mode/SKILL.md`. Choose one playbook for your assigned task.

Use only the skills and permissions available to the current agent. Keep manual skills manual and the private workflow outside Git. If Poteto Mode is unavailable, say so and continue with the project skills.

For Pi comparisons, start with `packages/coding-agent/scripts/parity-ledger.json`. Match Pi’s seven source entry files and supported subdirectories using the [source map](packages/coding-agent/README.md#source-root). Put all coding-agent tests, helpers and fixtures in `packages/coding-agent/scripts/test/`. Keep `packages/coding-agent/src/` runtime-only, including when a test needs access to private functions. Use [coding-agent-layout](.agents/skills/coding-agent-layout/SKILL.md) for placement and [verify-bloodypi](.agents/skills/verify-bloodypi/SKILL.md) for verification.

For AI work, follow the [package map](packages/ai/README.md#source-files-and-exports). Keep `packages/ai/src/` runtime-only. Put tests and shared fixtures under `packages/ai/scripts/test/` and exercise them with `./test.sh blood test packages/ai/scripts/test`. Test live tool dispatch through the coding-agent harness to preserve the dependency direction.

For agent work, follow the [agent source map](packages/agent/README.md#source-map). Keep `packages/agent/src/` runtime-only. Put agent tests and fixtures in `packages/agent/scripts/test/`. Test RPC and session replay from `packages/coding-agent/scripts/test/` to preserve dependency order.

For MCP work, follow the [MCP source map](packages/mcp/README.md#source-map). Keep `packages/mcp/src/` runtime-only. Put tests and shared fixtures in `packages/mcp/scripts/test/`. Exercise discovery over both HTTP and persistent stdio.

For TUI work, follow the [TUI source map](packages/tui/README.md#source-map). Keep `packages/tui/src/` runtime-only and put widgets under `src/components/`. Place tests and fixtures under `packages/tui/scripts/test/`. Exercise the coding-agent adapter in its own tests and verify keyboard and rendering changes in a real PTY.

## Conversational Style

- Keep answers short and concise.
- No emojis in commits, issues, PR comments, or code.
- No fluff or filler text. Technical prose only; be direct.
- Define unavoidable jargon before using it.
- Explain non-trivial designs as: problem, concrete example or short trace, then solution. State why the solution is necessary.
- When the user asks a question, answer it first before making edits or running implementation commands.
- When responding to feedback, state explicitly whether you agree or disagree before reporting changes.
- Wait for all parallel reviewers to finish and synthesize one combined report instead of relaying findings piecemeal.

## Blood 0.0.26 Code Invariants

- **No `let mut`:** Blood 0.0.26 does not have `let mut`. Use immutable `let` bindings, `mut param: T` function parameters, or struct/collection methods.
- **Pattern matching:** Use `if x is .Some(v)` and `match` with leading-dot enum variants (`.Some(v)`, `.None`, `.Ok(v)`, `.Err(e)`).
- **Dot paths only:** Use `.` for all module, type, and associated-function paths (`pi_ai.types.Message`, `std.sys.Fs`, `Decoder.new`), never `::`.
- **CLI arguments:** Read program arguments via `std.os.args()` (`std.os.args()[0]` is the first user argument when present).
- **Secrets:** Wrap API keys, bearer tokens, and credentials in `std.Redacted` so they cannot be printed or logged accidentally.
- **Capabilities and errors:** Declare explicit `needs { ... }` effect capabilities and `fails { ... }` error types on functions that perform I/O or can fail. Keep `workspace.blood` grants minimal.
- **No stubs or unrequested defensive checks:** Validate at trust boundaries (CLI args, JSON/SSE wire input, filesystem/RPC boundaries). Do not add redundant runtime guards between typed internal callers, and do not leave `TODO` stubs.

## Concept-First Module Layout

- Layer the 15 packages bottom-up with no upward or circular dependencies:
  `schema`, `telemetry`, `env` -> `ai`, `mcp` -> `agent` -> `tui` -> `durable`, `chord`, `jobs`, `repomap` -> `bloodmode`, `review` -> `coding-agent` -> `evals`.
- Keep one concept per `.blood` file, named after the concept.
- File order:
  1. First-line `//` comment stating what the file owns and guarantees.
  2. Imports.
  3. Exported types.
  4. Public entry points, followed by helpers in call order.
  5. Constants directly above their first user.
- Keep functions short and single-purpose. Replace boolean mode flags with two functions or a tagged enum.
- Comments explain *why* (cost, race, decided invariant), never *what* the next line does or review/ticket history.

## Commands and Wait Rules

Run commands from the repository root. Use `--db $(mktemp -d)` when multiple agents run `blood` concurrently in the same workspace.

- **Type and effect check:** `blood check` (or `blood --db $(mktemp -d) check`)
- **Lint:** `blood lint`
- **Isolated tests:** `./test.sh` or `./test.sh --release`
- **Pi suites:** `./test.sh scripts/test-suite.sh coding-agent` (also `durable`, `chord`, `other`). Pass `--list` to inspect selection.
- **Release binary:** `blood build pi_coding_agent.main --release -o ./bloodypi`

Never use `sleep N` to wait for a command. Start background commands with a PID and log file and wait on process exit or a log pattern under a hard timeout:

```bash
nohup <cmd> > /tmp/run.log 2>&1 & pid=$!
timeout 900 tail --pid=$pid -f /dev/null
```

Or wait for a log line:

```bash
timeout 900 grep -q -m1 '<pattern>' <(tail -F /tmp/run.log)
```

## Multi-Agent Shared-Worktree Git Safety

Multiple sessions may edit different files in this worktree concurrently. Never touch files outside your assignment.

- Stage explicit paths only: `git add <path1> <path2>`.
- **Banned commands:** `git add -A`, `git add .`, `git reset --hard`, `git checkout .`, `git clean -fd`, `git stash`, `git commit --no-verify`, force-push, and touching `main` directly.
- **PR review without checkout:** Inspect PRs with `gh pr view`, `gh pr diff`, `gh api`, and `git show <ref>:<path>`. Do not run `gh pr checkout` or `git switch`.
- **Multi-line comments:** Write to a temp file and pass `--body-file`.
- **PR merge gate (Codex and review threads):** Before merging any PR, wait for `chatgpt-codex-connector` (`codex-review-state:v1` `status: "completed"`, no `👀` reaction), inspect inline `reviewThreads`, top-level reviews, and issue comments on the current `headRefOid`, push fixes before replying with the commit SHA or a concrete disproof, and resolve every thread via GraphQL `resolveReviewThread`. Codex does not auto-re-review pushes; post `@codex review` via `--body-file` when a fresh pass on the new head is needed.
- **Never commit unless explicitly asked.**

## Subsystem Docs

Do not duplicate subsystem details here. Start at [docs/README.md](docs/README.md) and read only the row for your task:

- [docs/README.md](docs/README.md) — Task-routed doc hub (`ai`, `tools`, `tui`, `durable`, `chord`, `coding-agent`, `evals`)
- [docs/glossary.md](docs/glossary.md) — Canonical Kiva naming glossary, package map, and boundary allowlist
- [docs/process.md](docs/process.md) — Docs-with-code maintenance and API review rules
- [docs/slices.md](docs/slices.md) — 15-package vertical slice map and carry-over ledger
- [docs/benchmarks.md](docs/benchmarks.md) — `./bloodypi` vs `pi` benchmark methodology and results
