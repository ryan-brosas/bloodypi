# Benchmarks: `./bloodypi` vs `pi`

Measured comparison between the native Blood release binary (`./bloodypi`) and the upstream TypeScript/Bun CLI (`pi`).

## Environment and Methodology

- **Host:** Linux, 32 cores, load average `5.20 / 4.48 / 4.74` during measurement.
- **Runs:** 15 alternating A/B invocations per command (`bloodypi` then `pi`), 0 errors.
- **Peak RSS:** Measured via `os.wait4` `ru_maxrss` (`/usr/bin/time` was not installed on the host).
- **Target revision:** `feat/blood-port` (`e5bfae1`), built with `blood build pi_coding_agent.main --release -o ./bloodypi`.

## Measured Results

### Binary / Runtime Footprint

| Binary | Total Size | Breakdown |
|---|---|---|
| `./bloodypi` | `5,425,592 B` (`5.17 MiB`) | Single native ELF binary |
| `pi` | `91,148,672 B` (`86.93 MiB`) | Launcher `494 B` + `bun` `80,761,952 B` + `dist/bundle/` `10,386,226 B` |
| **Ratio** | **`16.8x` smaller** | — |

### Startup Latency (median [min–max], 15 alternating runs)

| Command | `./bloodypi` | `pi` | Speedup | Notes |
|---|---|---|---|---|
| `--version` | `1.08 ms` `[0.91–1.40]` | `188.06 ms` `[167.06–249.16]` | `174.9x` faster | — |
| `--help` | `1.43 ms` `[1.02–1.84]` | `1537.49 ms` `[1126.40–2210.87]` | `1078.7x` faster | — |
| `--list-models` | `2.33 ms` `[1.56–2.72]` | `1220.94 ms` `[1091.46–2031.61]` | `524.0x` faster | `bloodypi` prints `1,735 B` vs `pi` `11,176 B` |

### Peak RSS (`os.wait4` `ru_maxrss`)

| Command | `./bloodypi` | `pi` | Reduction |
|---|---|---|---|
| `--version` | `11,528 KiB` (`11.26 MiB`) | `127,244 KiB` (`124.26 MiB`) | `11.0x` lower |
| `--list-models` | `11,800 KiB` (`11.52 MiB`) | `346,664 KiB` (`338.54 MiB`) | `29.4x` lower |

## Limiter Analysis

`pi` pays `bun` JS runtime initialization plus parsing and evaluating the `10.39 MiB` JS bundle on every CLI invocation. `./bloodypi` is an ahead-of-time compiled native ELF binary with no runtime VM startup.

## Reproducing

1. Build the release binary:
   ```bash
   blood build pi_coding_agent.main --release -o ./bloodypi
   ```
2. Run an alternating A/B harness (15+ iterations per command) using `os.wait4` (or `/usr/bin/time -v` if available) to record wall-clock latency and `ru_maxrss` for `--version`, `--help`, and `--list-models`.
3. Report median, min, max, sample count, host load, and any output-size differences (such as `--list-models` catalog size).
