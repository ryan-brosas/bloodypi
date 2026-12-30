# Benchmarks: `./bloodypi` vs `pi` and Upstream Fabric Tools

Measured comparison between the stripped native Blood release binary (`./bloodypi`) and the upstream TypeScript/Bun CLIs (`pi` and `contour`), plus native Fabric Runtime timings (`map`, `jobs`, `bloodmode`).

## Environment and methodology

- **Host:** Linux `7.3.11-1-omarchy` (`x86_64`), 32 logical CPUs (`nproc`), load average `8.12, 12.75, 13.14` at start and `11.80, 13.28, 13.31` after completion.
- **Target revision:** `main` (`316dab9`), `./bloodypi` (`bloodypi 0.1.0`) built with `blood 0.0.26 (#9278c48e, store vintage #33f2e756)` via `blood build pi_coding_agent.main --release -o ./bloodypi` (stripped ELF binary, `12,907,048 B` / `12.31 MiB`, including native `pi_bloodmode`, `pi_jobs`, `pi_repomap`, and `pi_review`).
- **Baselines:** `pi` `1.12.0` and `contour` `0.5.2` running on `bun` `1.4.0` (`bun` binary alone is `80,761,952 B` / `77.02 MiB`).
- **CLI & review runs:** 10 alternating A/B invocations per benchmark, 0 errors, verifying exit status and non-empty structured output on every iteration.
- **Peak RSS:** Measured via `os.wait4` `ru_maxrss` because `/usr/bin/time` is not installed on this host.
- **PTY startup:** 5 runs of `./.agents/skills/verify-bloodypi/scripts/verify-pty.py --bin ./bloodypi --filter startup --json`, 0 errors.
- **Skipped differential comparison:** `upstream-pi-fovea` side-by-side timing was skipped because the `ast-grep` binary is not installed on this host.

## Measured results

### Binary and runtime footprint

Measured with `stat` on the target binary and runtime.

| Binary | Size | Notes |
|---|---|---|
| `./bloodypi` | `12,907,048 B` (`12.31 MiB`) | Single stripped native ELF binary (includes `bloodmode`, `jobs`, `map`, `review`) |
| `bun` runtime (`pi` / `contour`) | `80,761,952 B` (`77.02 MiB`) | Shared `bun` `1.4.0` binary before JS bundle/package payload (`pi` launcher `494 B`, `contour` launcher `5,195 B`) |

### CLI startup latency and peak RSS (`./bloodypi` vs `pi`)

Median and range across 10 alternating runs per command (`0` errors).

| Command | `./bloodypi` Latency | `pi` Latency | Speedup | `./bloodypi` RSS | `pi` RSS | RSS Reduction |
|---|---|---|---|---|---|---|
| `--version` | `1.29 ms` (`1.11 to 1.56 ms`) | `252.91 ms` (`219.94 to 384.78 ms`) | `196.1x` faster | `15,740 KiB` (`15,476 to 15,740`) | `125,928 KiB` (`124,284 to 127,044`) | `8.0x` lower |
| `--help` | `1.52 ms` (`1.22 to 1.85 ms`) | `1,503.02 ms` (`1,147.86 to 2,280.76 ms`) | `988.8x` faster | `15,740 KiB` (`15,740 to 15,740`) | `345,150 KiB` (`338,640 to 347,372`) | `21.9x` lower |

Output sizes: `--version` emitted `15 B` (`./bloodypi`) vs `7 B` (`pi`); `--help` emitted `4,227 B` (`./bloodypi`) vs `11,191 B` (`pi`).

### PTY startup first-byte latency

Time from process spawn to first byte emitted in a PTY (`--no-session`), measured across 5 runs of `verify-pty.py --filter startup --json` (`0` errors).

| Binary | Median | Range | Speedup |
|---|---|---|---|
| `./bloodypi --no-session` | `6.8 ms` | `6.1 to 8.6 ms` | `218.2x` faster |
| `pi --no-session` | `1,483.5 ms` | `1,264.8 to 1,612.9 ms` | Baseline |

### Staged structural review (`./bloodypi review` vs `contour`)

10 alternating A/B runs of `review --staged --json` against an identical temporary Git repository with a staged TypeScript file containing nested conditionals and loops (`0` errors).

| Binary | Median Latency | Range | Speedup | Peak RSS | Output Size |
|---|---|---|---|---|---|
| `./bloodypi review --staged --json` | `20.49 ms` | `17.04 to 24.66 ms` | `17.6x` faster | `15,740 KiB` (`15,740 to 15,740`) | `1,157 B` |
| `contour review --staged --json` | `361.57 ms` | `306.51 to 500.09 ms` | Baseline | `109,394 KiB` (`102,136 to 112,044`) | `2,173 B` |

### Native Fabric Runtime operations (`./bloodypi`)

10 runs per operation on `316dab9` (`0` errors).

| Operation | Median Latency | Range | Peak RSS | Output / Work Verified |
|---|---|---|---|---|
| `map sketch --budget 2000` (BloodyPi repo) | `174.99 ms` | `165.36 to 187.05 ms` | `32,858 KiB` (`32,508 to 33,448`) | `825 B` token-budgeted map |
| `map impact --target packages/repomap/src/lib.blood --budget 2000` | `188.02 ms` | `180.59 to 202.89 ms` | `33,386 KiB` (`32,428 to 33,908`) | `7,994 B` diffused impact report |
| `jobs` lifecycle (`start` + `wait` + `tail` + `close`, 4 spawns) | `18.71 ms` | `18.41 to 19.32 ms` | `15,996 KiB` | Detached spawn, `exited` wait, `bench_ok` tail, cleanup |
| `bloodmode eval` (Lua `call_tool('read', ...)` on `workspace.blood`) | `1.50 ms` | `1.32 to 1.66 ms` | `15,996 KiB` | `675 B` JSON with `Workspace` contents |
| `bloodmode mesh put` + `mesh get` (2 spawns) | `23.13 ms` | `22.37 to 24.67 ms` | `15,996 KiB` | Atomic CAS write + verified `"v1"` read |

## Limiter analysis

- **CLI & `contour` startup:** `pi` and `contour` initialize the `bun` `1.4.0` runtime and load JS modules on every invocation (`252.91 ms` to `1,503.02 ms` wall, `109 MiB` to `345 MiB` RSS). `./bloodypi` is ahead-of-time compiled to native x86-64 machine code and completes `--version`, `--help`, and `bloodmode eval` in `1.29 to 1.52 ms` at `15,740 to 15,996 KiB` RSS (`15.4 to 15.6 MiB`).
- **`map sketch` and `map impact`:** Bounded by workspace file walking, multi-language symbol/import parsing, and Chebyshev heat diffusion across the repository (`~33 MiB` RSS, `175 to 188 ms`).
- **`jobs` and `bloodmode mesh`:** Multi-command lifecycles include repeated OS process spawn overhead (4 subprocesses for `jobs`, 2 for `mesh put` + `get`).

## Reproducing

1. Build the stripped release binary:
	```bash
	TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) build pi_coding_agent.main --release -o ./bloodypi
	strip --strip-unneeded ./bloodypi
	```
2. Run PTY startup verification:
	```bash
	./.agents/skills/verify-bloodypi/scripts/verify-pty.py --bin ./bloodypi --filter startup --json
	```
3. Run 10 alternating A/B invocations via `os.wait4` for `./bloodypi` vs `pi` (`--version`, `--help`), `./bloodypi review --staged --json` vs `contour review --staged --json` on a staged TS diff, and 10 runs each of `map sketch`, `map impact`, `jobs start/wait/tail/close`, `bloodmode eval`, and `bloodmode mesh put/get`.
