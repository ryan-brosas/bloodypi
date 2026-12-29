---
name: verify-bloodypi
description: >-
  Verifies BloodyPi builds, tests, lint, TUI/PTY behavior, scrolling, overlays,
  models/auth, RPC, and pi parity. Use when validating changes to BloodyPi,
  running release or test gates, or checking interactive terminal behavior.
---

# Verify BloodyPi

## Rules

- Always set `TMPDIR=/var/tmp` and pass `--db $(mktemp -d /var/tmp/blood-XXXX)` to `blood` commands.
- Never read, print, or log real secrets from `~/.bloodypi/agent/auth.json` or live credential env vars. Use synthetic fixtures.
- Always test interactive TUI changes in a real PTY with a terminal emulator supporting CSI ECH (`\x1b[NX`).
- Never loosen test assertions, skip failing checks, or treat skipped checks as passes.

## Verification Gates

Run the workspace gate script from the repo root:

```bash
./.agents/skills/verify-bloodypi/scripts/verify-gates.sh
```

Or run individual gates with isolated temp/db paths:

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check
blood --db "$DB_DIR" lint
blood --db "$DB_DIR" test
blood --db "$DB_DIR" test --release
blood --db "$DB_DIR" build pi_coding_agent.main --release -o ./bloodypi
```

## TUI & PTY Verification

Run the PTY harness for interactive TUI, scrolling, mouse wheel/scrollbar, overlay (`ModelPicker`, etc.), and `/3d` rendering checks:

```bash
python3 ./.agents/skills/verify-bloodypi/scripts/verify-pty.py --bin ./bloodypi
```

Ensure the PTY test uses a real VT/ANSI emulator (such as `pyte`) rather than naive regex/substring matching so CSI ECH (`\x1b[NX`) clears and cursor positioning are evaluated accurately.

## CLI, Models/Auth, Tools E2E, RPC, and Parity

- **Tools E2E**: Run the loopback OpenAI Responses SSE harness against the compiled binary (`write`, `read`, `edit`, `grep`, `find`, `ls`, `bash`, non-git `grep`/`find`, and `--tools` filtering):

  ```bash
  python3 ./.agents/skills/verify-bloodypi/scripts/verify-tools-e2e.py --bin ./bloodypi
  ```

- **Models & auth**: Verify `models-store.json` uses the provider-keyed schema and `--list-models` enforces auth-only gating (e.g., `OPENAI_API_KEY` must not unlock `openai-codex`).
- **RPC**: Verify `--mode rpc` NDJSON command/event round-trips against `pi` parity expectations.
- **Parity**: Compare CLI flags, output modes, and interactive keybindings/overlays against `pi` where applicable.

## Known Pitfalls

See [pitfalls.md](./references/pitfalls.md) for the catalog of real failure modes and fixes.
