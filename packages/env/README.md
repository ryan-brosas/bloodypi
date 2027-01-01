# pi_env

Platform path resolution, bounded `.gitignore`-aware file listing, stateful fuzzy file search, binary wire framing, multiplexed daemon connections, remote HTTP proxying, local/remote execution environments, durable file readers/scanners/fsync/spill helpers, cancellable subprocess execution, streaming directory watching, SSH host-key/deployment tooling, and kept-PTY terminal control.

## Purpose and layer

`pi_env` sits in the foundational layer of the 15-package workspace (`workspace.blood`). It has zero internal `pi_*` dependencies and is consumed by higher layers such as `pi_coding_agent`.

## Dependencies and capability grants

`packages/env/package.blood` defines a runtime-only `pi_env` batch (`packages/env/src/*.blood`), a test-only `tests` batch (`packages/env/scripts/test/*.blood`, excluding `packages/env/scripts/test/live/*.blood`), and a `live` leaf batch (`packages/env/scripts/test/live/*.blood`) for `pub fn main() -> u8` live daemon harnesses (kept out of default `./test.sh` because Blood `0.0.30` collects `test "..."` items from every batch regardless of `.Test`). It declares three already-locked Blood dependencies (zero additional workspace capability grants):

- `walk` (`source: .Blood`, `caps: [.Env, .Fs]`, `allow_ffi: true`)
- `fuzzy` (`source: .Blood`)
- `ansi` (`source: .Blood`, pure)

Runtime functions declare explicit `needs` capabilities from `std.sys.Env`, `std.sys.Fs`, `std.sys.Process`, `std.sys.Clock`, `std.sys.Random`, and `std.tasks.Tasks`.

## Source files and upstream map

Top-level `packages/env/src/` mirrors `upstream-pi/packages/env/src/` 1-to-1 (13 files):

| BloodyPi (`packages/env/src/`) | Namespace | Upstream (`upstream-pi/packages/env/src/`) | Role |
|---|---|---|---|
| `lib.blood` | `pi_env` | `index.ts` | Package root exporting `PROTOCOL_VERSION`, `ready`, and `protocol_version`. |
| `errors.blood` | `pi_env.errors` | `errors.ts` | Typed `EnvError` enum with `describe`, `from_io`, and `from_remote_code` (`ERR_FS_EISDIR` maps to `.Io`, matching `errors.ts` and `docs/semantics.md`). |
| `paths.blood` | `pi_env.paths` | `paths.ts` | `Platform`, `PiFolders`, `EnvPaths`, `PiInstanceFolders`, `pi_folders_for`, `env_paths_for`, `pi_instance_folders`, `remote_tools_dir`, `remote_uploads_dir`, `pi_folders_on`, `env_paths_on` (`"pi"`/`"Pi"`), and `xdg_{config,cache,data,state}_home`. |
| `list_files.blood` | `pi_env.list_files` | `list-files.ts` | `FileKind`, `FileEntry`, `ListFilesOptions`, `ListFilesResult`, `FileEntriesResult`, `list_files`, `list_files_with_options`, `list_file_entries_with_options`, and `decode_list_files_payload`. |
| `file_search.blood` | `pi_env.file_search` | `file-search.ts` | `FileMatch`, `RemoteFileSearchOptions`, `FileSearchMatch`, `FileSearchResult`, `search_files`, and `FileSearchSession`. |
| `connection.blood` | `pi_env.connection` | `connection.ts` | Wire protocol framing (folded from former `frame.blood`), `PI-ENV <token>\n` sync-line scanner, big-endian 16 MiB codec, `FrameDecoder`, multiplexed `Connection` with auto-restart, `TransportCallbacks` / `ConnectionFactory`, `generate_token`, `LoopbackEndpoint`, `StdioPipeTransport`, `RemoteInfo`, `RemoteError`, automatic 5 s / 30 s liveness, `cancel`/`kill`, and ANSI-sanitized stderr tail capture. |
| `daemon_commands.blood` | `pi_env.daemon_commands` | `daemon-commands.ts` | `DaemonCommands` and `DaemonCommandsExecutionEnv` running `exec` / `exec_with_timer` and `cleanup` (`mode: "kill"`) with integer `timeout_ms` (timer started before `cwd()` and `start_request`), windowing/spilling, and timeout/abort/callback-error precedence. |
| `http.blood` | `pi_env.http` | `http.ts` | `HttpProxyClient`, `MachineHttp` (`open_http`), and `ConnectionFetch` (`connection_fetch`) speaking `hello` / `http` / `httpCredit` (1 MiB window, 256 KiB grant step), CSPRNG tokens, redirect policy (`Follow` max 20, `Manual`, `Error`), cross-origin credential stripping, and `std.Redacted<str>` headers. |
| `process.blood` | `pi_env.process` | `process.ts` | Local `run_command`, `run_command_with_options`, `run_command_exec`, plus remote `RemoteProcess` and `open_process` (`process`, 1 MiB chunked `processWrite`, `processCloseStdin`, `close`). |
| `remote_env.blood` | `pi_env.remote_env` | `remote-env.ts` | Algebraic `ExecutionEnv` service (`default LocalExecutionEnv` with linear fd-pinned `ReaderHandle`, `TMPDIR`/`TMP`/`TEMP` `mkdtemp`, `ERR_FS_EISDIR` on non-recursive dir `rm`), plus `RemoteExecutionEnv` (`join_path`, `READ_FILE_MAX` 2 GiB guard, 512 KiB staged writes with `parents`, 256 KiB pipelined reads, `raw`-byte POSIX `read_dir` sorting, `read_text_file`, `create_temp_file`, `RemoteTextLineReader` / `open_text_line_reader` / `read_text_lines`, `poll_watch` / `reconnect_watch` / `stop_watch`, timer-before-`info()` `exec`). |
| `ssh.blood` | `pi_env.ssh` | `ssh.ts` | `SshTarget`, `SshConnectionSpec`, `SshConnectOptions`, `SshConnected`, `SshConnection`, quoting, hardened argv builders, `HostKeyError`, `scan_host_key`/`accept_host_key`/`forget_host_key`/`check_host_key`, platform probe, `packaged_daemon`, `local_daemon`, `run_daemon`, `deploy_daemon_commands`, `deploy_daemon`, `ssh_connection`, and `connect_ssh`. |
| `terminal.blood` | `pi_env.terminal` | `terminal.ts` | `DEFAULT_REPLAY_MAX_BYTES` (4 MiB), `ReplaySlice`, `TerminalReplayBuffer`, `RemoteTerminal`, `open_terminal`, `attach_terminal`, `list_terminals`, `close_terminal`, and `TerminalForeground`. |
| `watch.blood` | `pi_env.watch` | `watch.ts` | Local `DirectorySnapshot` / `snapshot_directory` / `diff_snapshots`, plus streaming daemon `RemoteWatcher` (`watch`, `poll_change`, `poll_and_dispatch`, reconnect backoff, and `FileChange.Overflow`). |

### Quarantined local helpers (`packages/env/src/local/`)

Five durable-origin modules live under `src/local/` (`pi_env.local.*`) pending final package ownership confirmation:

- `src/local/binary_reader.blood` (`pi_env.local.binary_reader`): `FileInfo`, `TextLine`, `DirPage`, `BinaryReader`, `TextLineReader`, `DirReader`.
- `src/local/decode.blood` (`pi_env.local.decode`): `starts_with_bom`, `RangeDecoder`, `StreamDecoder`.
- `src/local/fsync.blood` (`pi_env.local.fsync`): `flush_file`, `flush_dir`.
- `src/local/line_scan.blood` (`pi_env.local.line_scan`): `LineScan`, `LineScanner`.
- `src/local/shell_spill.blood` (`pi_env.local.shell_spill`): `ShellSpillOptions`, `ShellOutputWindow`, `ShellOutputSkip`, `OutputStream`, `ShellOutputInfo`, `ShellExitedBeforeTimeout`, `ShellExecResult`, `ShellSpillTracker`, `OutputWindowBuffer`.

### Architecture decisions (locked)

- **Daemon binary:** Standalone native Blood `0.0.30` daemon under `packages/env/daemon/` (`pi-env`) built via `packages/env/scripts/build-daemon.sh`; root `workspace.blood`, root `package.lock`, and `packages/env/package.blood` stay untouched.
- **Native `pi-env http` TLS divergences (`tls.awslc`):** Unlike upstream Rust (`rustls` + `aws-lc-rs`), Blood `tls.awslc` (`v5.19.0-1`) is **TLS 1.3 only** (`tls_shim.c` pins both min and max protocol version to `TLS1_3_VERSION`, so TLS 1.2-only servers fail handshake) and does **not** offer the hybrid post-quantum **`X25519MLKEM768`** key-exchange group (`tls.Group` supports `X25519`, `Secp256r1`, and `Secp384r1` only).
- **`src/local/` ownership:** Keep the five durable-origin helpers quarantined under `packages/env/src/local/` until `packages/durable` is rewritten, then move them into `packages/durable`.
- **Pi Roam `agent` surface:** Defer `docs/agent.md` / `forwards` / Radius relay until a BloodyPi consumer needs it.
- **BloodyPi local/XDG helpers:** Keep `paths.xdg_*`, `list_files.list_files`, and `file_search.search_files` as documented `pi_env` convenience exports; `LocalExecutionEnv` defaults to in-process `walk` + `fuzzy`.

## Tests

Offline tests live under `packages/env/scripts/test/*.blood` (`paths_tests.blood`, `connection_tests.blood`, `ssh_tests.blood`, `old_daemon_tests.blood`, `local_tests.blood`, `fuzz_tests.blood`) and run in default `./test.sh`.

Live daemon harnesses live under `packages/env/scripts/test/live/*.blood` (`daemon.blood`, `with_tmpdir.blood`, `paths.blood`, `connection.blood`, `remote.blood`, `remote_abort.blood`, `conformance.blood`, `differential.blood`, `http.blood`, `process.blood`, `terminal.blood`, `kept_terminal.blood`, `file_search.blood`, `watch.blood`, and umbrella `all.blood`) as `pub fn main() -> u8` entrypoints (no `test "..."` items), failing if `PI_ENV_DAEMON` is unset:

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/env
blood --db "$DB" test packages/env/scripts/test
blood --db "$DB" test packages/env/scripts/test --release
PI_ENV_DAEMON=/var/tmp/pi-env-target/debug/pi-env blood --db "$DB" run pi_env.live.all.main
```
