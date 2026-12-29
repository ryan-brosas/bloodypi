# Benchmarks: `./bloodypi` vs `pi`

Measured comparison between the stripped native Blood release binary (`./bloodypi`) and the upstream TypeScript and Bun CLI (`pi`).

## Environment and methodology

- **Host:** Linux `7.3.11-1-omarchy` (`x86_64`), 32 logical CPUs (24 cores), load average `5.48 / 6.07 / 6.72` at start and `9.45 / 7.36 / 7.13` after CLI runs.
- **Target revision:** `main` (`894b0c0`), `./bloodypi` (`pi 0.1.0 (bloodypi)`) built with `blood 0.0.26 (#9278c48e, store vintage #33f2e756)` via `blood build pi_coding_agent.main --release -o ./bloodypi` (stripped ELF 64-bit LSB PIE executable).
- **Baseline:** `pi` `1.12.0` running on `bun` `1.4.0`.
- **CLI runs:** 15 alternating A/B invocations per flag (`./bloodypi` then `pi`), 0 errors.
- **Peak RSS:** Measured via `os.wait4` `ru_maxrss` because `/usr/bin/time` is not installed on this host.
- **PTY startup:** 5 runs of `./.agents/skills/verify-bloodypi/scripts/verify-pty.py --filter startup --json`, 0 errors.

## Measured results

### Binary and runtime footprint

Measured with `stat` across the binary and runtime files.

| Binary | Total size | Breakdown |
|---|---|---|
| `./bloodypi` | `6,161,112 B` (`5.88 MiB`) | Single stripped native ELF binary |
| `pi` | `91,148,672 B` (`86.93 MiB`) | Launcher `494 B`, `bun` `80,761,952 B`, `dist/bundle/` `10,386,226 B` |
| **Ratio** | **`14.8x` smaller** | Single binary vs runtime plus bundle |

### CLI startup latency

Median and range across 15 alternating runs per command.

| Command | `./bloodypi` | `pi` | Speedup | Output size |
|---|---|---|---|---|
| `--version` | `1.62 ms` (`1.34 to 2.07 ms`) | `364.34 ms` (`261.68 to 454.57 ms`) | `225.3x` faster | `20 B` vs `7 B` |
| `--help` | `1.53 ms` (`1.12 to 2.56 ms`) | `1,269.86 ms` (`1,153.07 to 2,335.28 ms`) | `831.6x` faster | `3,662 B` vs `11,191 B` |
| `--list-models` | `871.99 ms` (`856.87 to 901.44 ms`) | `1,157.37 ms` (`911.14 to 1,518.01 ms`) | `1.3x` faster | `7,653 B` vs `11,176 B` |

### Peak RSS

Median and range of `os.wait4` `ru_maxrss` across 15 alternating runs per command.

| Command | `./bloodypi` | `pi` | Reduction |
|---|---|---|---|
| `--version` | `13,192 KiB` (`12,920 to 13,192 KiB`, `12.88 MiB`) | `125,340 KiB` (`123,404 to 127,120 KiB`, `122.40 MiB`) | `9.5x` lower |
| `--help` | `13,192 KiB` (`13,192 to 13,192 KiB`, `12.88 MiB`) | `346,836 KiB` (`334,200 to 349,152 KiB`, `338.71 MiB`) | `26.3x` lower |
| `--list-models` | `13,192 KiB` (`13,192 to 13,192 KiB`, `12.88 MiB`) | `349,208 KiB` (`333,828 to 352,756 KiB`, `341.02 MiB`) | `26.5x` lower |

### PTY startup first-byte latency

Time from process spawn to first byte emitted in a PTY (`--no-session`), measured across 5 runs of `verify-pty.py --filter startup --json`.

| Binary | Median | Range | Speedup |
|---|---|---|---|
| `./bloodypi --no-session` | `160.3 ms` | `153.1 to 162.4 ms` | `5.8x` faster |
| `pi --no-session` | `932.3 ms` | `878.2 to 1,034.1 ms` | Baseline |

## Limiter analysis

- **`--version` and `--help`:** `pi` initializes the `bun` JavaScript runtime and parses the `10.39 MiB` `dist/bundle/` on every invocation. `./bloodypi` is ahead-of-time compiled to native x86-64 machine code and exits in under `2.6 ms`.
- **`--list-models`:** `./bloodypi --list-models` calls `refresh_configured_provider_catalogs` in `packages/coding-agent/src/main.blood`, which performs HTTP requests when cached provider catalogs are stale. In a single-run `ru_utime` and `ru_stime` check, `./bloodypi --list-models` used `4.03 ms` user CPU and `2.87 ms` sys CPU out of `880.14 ms` wall time, while `pi --list-models` used `1,156.07 ms` user CPU and `157.07 ms` sys CPU out of `935.67 ms` wall time.

## Reproducing

1. Build the release binary:
	```bash
	blood build pi_coding_agent.main --release -o ./bloodypi
	```
2. Run 15 alternating A/B invocations for `--version`, `--help`, and `--list-models` using `os.wait4` (or `/usr/bin/time -v` if installed) to record wall-clock latency, `ru_maxrss`, exit status, and stdout byte count.
3. Run PTY startup measurement:
	```bash
	./.agents/skills/verify-bloodypi/scripts/verify-pty.py --filter startup --json
	```
4. Report median, min, max, sample count, error count, host load, and any output-size differences.
