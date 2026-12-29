# Contributing to BloodyPi

This guide covers how to contribute to BloodyPi without wasting review cycles.

## Philosophy

BloodyPi's core is minimal and layered bottom-up across the 12 workspace packages (`schema`, `telemetry`, `env` -> `ai`, `mcp` -> `agent` -> `tui` -> `codemode`, `durable`, `chord` -> `coding-agent` -> `evals`). Keep one concept per `.blood` file, avoid upward or circular package dependencies, and keep additions that belong in skill, prompt, or theme packs out of core.

## The one rule

You must understand your code. If you cannot explain what your changes do and how they interact with the rest of the workspace, your pull request will be closed.

Using AI tools to write code is fine. Submitting unreviewed code that violates Blood `0.0.26` invariants or fails verification gates is not. Run agents from the repository root so they follow [AGENTS.md](AGENTS.md).

## Blood 0.0.26 and repo rules

All contributions must follow [AGENTS.md](AGENTS.md):

- **No `let mut`:** Use immutable `let` bindings, `mut param: T` parameters, or collection methods.
- **Dot paths and leading-dot variants:** Use `.` for all module, type, and function paths (`pi_ai.types.Message`, `Decoder.new`), and `if x is .Some(v)` / `.Ok(v)` / `.Err(e)` for pattern matching.
- **Secrets:** Wrap API keys, bearer tokens, and credentials in `std.Redacted`. Never log or print real credentials from `~/.bloodypi/agent/auth.json` or live environment variables.
- **Capabilities and errors:** Declare explicit `needs { ... }` effect capabilities and `fails { ... }` error types on functions that perform I/O or can fail. Keep `workspace.blood` grants minimal.
- **No `sleep` loops or `$PWD`:** Wait on process exit or log patterns under `timeout`, and resolve paths via `/proc/self/cwd` (`getcwd()`).
- **Docs with code:** Update the relevant docs under [docs/](docs/README.md) and package READMEs when changing public APIs, CLI flags, or module structure.

## Before submitting a pull request

Run the full verification gate suite from the repository root:

```bash
./.agents/skills/verify-bloodypi/scripts/verify-gates.sh
```

That script runs `blood check`, `blood lint`, `blood test`, `blood test --release`, and `blood build pi_coding_agent.main --release -o ./bloodypi` using `TMPDIR=/var/tmp` and isolated `--db $(mktemp -d /var/tmp/blood-XXXX)` directories so concurrent builds do not contend on the Blood database lock.

If your change touches `pi_tui`, CLI output, RPC, or HTML export, also run the PTY verification harness:

```bash
python3 ./.agents/skills/verify-bloodypi/scripts/verify-pty.py ./bloodypi
```

See [verify-bloodypi](.agents/skills/verify-bloodypi/SKILL.md) and [docs/process.md](docs/process.md) for details.

## Git safety in shared worktrees

- Stage explicit paths only (`git add <path1> <path2>`).
- Never run `git add -A`, `git add .`, `git reset --hard`, `git checkout .`, `git clean -fd`, `git stash`, or `git commit --no-verify`.
- Never force-push or commit directly to `main`.
- Do not include emojis in commits, issues, PR comments, or code.

## Issue and PR quality bar

Keep issues and pull requests short, concrete, and reproducible:

- State the bug, affected package, and exact command or reproducer.
- Include `blood --version` and `./bloodypi --doctor` output when reporting environment or build failures.
- Explain why a change is needed and what verification gates passed after your final edit.
