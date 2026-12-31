# pi_env

Platform path resolution, bounded `.gitignore`-aware file listing, stateful fuzzy file search, binary wire framing, multiplexed daemon connections, remote HTTP proxying, local/remote execution environments, durable file readers/scanners/fsync/spill helpers, cancellable subprocess execution, streaming directory watching, SSH host-key/deployment tooling, and kept-PTY terminal control.

## Purpose and layer

`pi_env` sits in the foundational layer of the 15-package workspace (`workspace.blood`). It has zero internal `pi_*` dependencies and is consumed by higher layers such as `pi_coding_agent`.

## Dependencies and capability grants

`packages/env/package.blood` defines a runtime-only `pi_env` batch (`packages/env/src/*.blood`) and a test-only `tests` batch (`packages/env/scripts/test/*.blood`), with three already-locked Blood dependencies (zero additional workspace capability grants):

- `walk` (`source: .Blood`, `caps: [.Env, .Fs]`, `allow_ffi: true`)
- `fuzzy` (`source: .Blood`)
- `ansi` (`source: .Blood`, pure)

Runtime functions declare explicit `needs` capabilities from `std.sys.Env`, `std.sys.Fs`, `std.sys.Process`, `std.sys.Clock`, and `std.tasks.Tasks`.

## Source files and exports

- `src/lib.blood` (`pi_env`): Package root exporting `PROTOCOL_VERSION`, `ready`, and `protocol_version`.
- `src/errors.blood` (`pi_env.errors`): Typed `EnvError` enum (`NotFound`, `PermissionDenied`, `AlreadyExists`, `NotDirectory`, `IsDirectory`, `Invalid`, `NotSupported`, `Timeout`, `Cancelled`, `ProcessFailed`, `ConnectionLost`, `Io`) with `describe`, `from_io`, and `from_remote_code`.
- `src/paths.blood` (`pi_env.paths`): `Platform` (`Linux`, `MacOS`, `Windows`, `Android`), `PiFolders`, `EnvPaths`, `PiInstanceFolders`, `Platform.parse`, `host_platform`, `pi_folders_for`, `env_paths_for`, `pi_instance_folders`, `remote_tools_dir`, `remote_uploads_dir`, plus host helpers `pi_folders_on`, `env_paths_on`, `xdg_config_home`, `xdg_cache_home`, `xdg_data_home`, and `xdg_state_home` matching `upstream-pi/packages/env/docs/platform-paths.json`.
- `src/frame.blood` (`pi_env.frame`): Wire protocol framing matching `upstream-pi/packages/env/docs/protocol.md` — `PI-ENV <token>\n` sync-line encoder/scanner (discarding up to 1 MiB sliding shell startup noise), big-endian `u32 length | u8 type | u32 id | u32 json_length | UTF-8 JSON | payload` codec (16 MiB cap), `FrameType`, `FrameError`, `Frame`, and streaming `FrameDecoder`.
- `src/connection.blood` (`pi_env.connection`): Multiplexed `Connection`, algebraic `Transport` service, `LoopbackEndpoint` / `create_loopback_pair`, `StdioPipeTransport`, `RemoteInfo`, `node_platform`, `RemoteError`, `is_connection_lost`, `Reply`, `EventFrame`, request/response ID multiplexing, streaming events, `cancel`/`kill`, heartbeat/silence detection (5 s ping / 30 s limit), session-bound handle guards, and ANSI-sanitized stderr tail capture via `ansi.strip_into`.
- `src/daemon_commands.blood` (`pi_env.daemon_commands`): `DaemonCommands` and `DaemonCommandsExecutionEnv` running `exec` and `cleanup` (`Cancel { mode: "kill" }`) over `Connection`, with output windowing/spilling and timeout/abort/callback-error precedence.
- `src/http.blood` (`pi_env.http`): `HttpProxyClient`, `MachineHttp` (`open_http`), and `ConnectionFetch` (`connection_fetch`) speaking `hello` / `http` / `httpCredit` (1 MiB window, 256 KiB grant step), redirect policy (`Follow` max 20, `Manual`, `Error`), cross-origin credential stripping, and `std.Redacted<str>` header protection.
- `src/decode.blood` (`pi_env.decode`): `starts_with_bom`, `RangeDecoder`, and `StreamDecoder` for chunk-boundary-safe UTF-8 decoding with leading-only BOM stripping.
- `src/line_scan.blood` (`pi_env.line_scan`): Bounded-memory single-pass `LineScanner` and `LineScan`.
- `src/binary_reader.blood` (`pi_env.binary_reader`): `FileInfo`, `TextLine`, `DirPage`, `BinaryReader` (linear fd-pinned positional reads + `scan_lines`), `TextLineReader`, and paginated `DirReader`.
- `src/fsync.blood` (`pi_env.fsync`): `flush_file` and `flush_dir` durable flush helpers.
- `src/shell_spill.blood` (`pi_env.shell_spill`): `ShellSpillOptions`, `ShellOutputWindow`, `ShellOutputSkip`, `OutputStream`, `ShellOutputInfo`, `ShellExitedBeforeTimeout`, `ShellExecResult`, `ShellSpillTracker`, and `OutputWindowBuffer`.
- `src/list_files.blood` (`pi_env.list_files`): `FileKind`, `FileEntry`, `ListFilesOptions`, `ListFilesResult`, `FileEntriesResult`, `list_files`, `list_files_with_options`, `list_file_entries_with_options`, `decode_list_files_payload`, and legacy `LocalExecutionEnv`.
- `src/file_search.blood` (`pi_env.file_search`): `FileMatch`, `RemoteFileSearchOptions`, `FileSearchMatch`, `FileSearchResult`, `search_files`, and stateful `FileSearchSession`.
- `src/process.blood` (`pi_env.process`): Local `run_command`, `run_command_with_options`, `run_command_exec`, plus remote `RemoteProcess` and `open_process` (`process`, 1 MiB chunked `processWrite`, `processCloseStdin`, `close`).
- `src/watch.blood` (`pi_env.watch`): Local `DirectorySnapshot` / `snapshot_directory` / `diff_snapshots`, plus streaming daemon `RemoteWatcher` (`watch`, `poll_change`, reconnect backoff, and `FileChange.Overflow`).
- `src/ssh.blood` (`pi_env.ssh`): `SshTarget`, `SshConnectionSpec`, `parse_ssh_target`, `shell_quote_posix`, `shell_quote_powershell`, `encode_powershell_command`, `ssh_arguments`, `build_ssh_argv`, `ssh_spec_arguments`, `HostKeyError` (`Unknown`, `Changed`, `InvalidLine`, `SshFailed`, `Io`), `parse_host_key_line`, `check_host_key`, `scan_host_key`, `accept_host_key`, `forget_host_key`, `parse_platform_probe`, `detect_platform`, `deploy_daemon_commands`, and `deploy_daemon`.
- `src/remote_env.blood` (`pi_env.remote_env`): Expanded algebraic `ExecutionEnv` service (`default LocalExecutionEnv`) covering `cwd`, `read_bytes`, `write_bytes`, `exists`, `lstat`, `realpath`, `mkdir`, `rm`, `rename`, `truncate`, `fsync`, `fsyncdir`, `mkdtemp`, `open_reader`/`pread`/`close_reader`, `scan_lines`, `read_dir`, `list_files`, `search_open`/`search_query`, `watch`, `exec`, `cleanup`, plus daemon-backed `RemoteExecutionEnv` (512 KiB staged writes, 256 KiB pipelined reads).
- `src/terminal.blood` (`pi_env.terminal`): `DEFAULT_REPLAY_MAX_BYTES` (4 MiB), `ReplaySlice`, `TerminalReplayBuffer`, plus `RemoteTerminal`, `open_terminal`, `attach_terminal`, `list_terminals`, `close_terminal`, and `TerminalForeground`.

## Tests

All tests live outside `src/` under `packages/env/scripts/test/`:

- `scripts/test/env_tests.blood`: Unit and real-host integration tests covering existing modules.
- `scripts/test/paths_conformance_tests.blood`: Conformance suite covering every platform case in `upstream-pi/packages/env/docs/platform-paths.json` plus `remote_tools_dir` and `remote_uploads_dir`.
- `scripts/test/frame_tests.blood`: Sync-line noise skipping, big-endian framing, 16 MiB cap, truncated/malformed frame rejection.
- `scripts/test/connection_tests.blood`: Mock daemon handshake, multiplexed concurrent out-of-order requests, streaming events, cancel/kill, connection loss, heartbeat silence timeout, session handle guards, and stderr ANSI sanitization.
- `scripts/test/remote_env_tests.blood`: `RemoteExecutionEnv` staged 512 KiB writes + pipelined 256 KiB reads + full FS ops, `DaemonCommands`, `HttpProxyClient` 1 MiB credit flow + redirect & cross-origin credential stripping + nested `open_http`/`connection_fetch`, `RemoteProcess`, `RemoteTerminal`, `RemoteWatcher`, `SshConnectionSpec`/host keys/platform probe/deploy commands, `LineScanner`/`StreamDecoder`/`BinaryReader`/`TextLineReader`/`DirReader`/`fsync`/`ShellOutputWindow`.

## Check, lint, and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/env
blood --db "$DB" test packages/env/scripts/test
blood --db "$DB" test packages/env/scripts/test --release
```
