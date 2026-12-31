# pi_env

Platform path resolution, bounded `.gitignore`-aware file listing, stateful fuzzy file search, cancellable subprocess execution, directory snapshot watching, injection-safe SSH argv construction, algebraic execution environments, and kept-PTY replay buffering.

## Purpose and layer

`pi_env` sits in the foundational layer of the 15-package workspace (`workspace.blood`). It has zero internal `pi_*` dependencies and is consumed by higher layers such as `pi_coding_agent`.

## Dependencies and capability grants

`packages/env/package.blood` defines a runtime-only `pi_env` batch (`packages/env/src/*.blood`) and a test-only `tests` batch (`packages/env/scripts/test/*.blood`), with two Blood stdlib dependencies:

- `walk` (`source: .Blood`, `caps: [.Env, .Fs]`, `allow_ffi: true`)
- `fuzzy` (`source: .Blood`)

Runtime functions declare explicit `needs` capabilities from `std.sys.Env`, `std.sys.Fs`, `std.sys.Process`, `std.sys.Clock`, and `std.tasks.Tasks` (for cancellable subprocess runs).

## Source files and exports

- `src/lib.blood` (`pi_env`): Package root exporting `ready`.
- `src/errors.blood` (`pi_env.errors`): Typed `EnvError` enum (`NotFound`, `PermissionDenied`, `AlreadyExists`, `NotDirectory`, `IsDirectory`, `Timeout`, `Cancelled`, `ProcessFailed`, `ConnectionLost`, `Io`) with `EnvError.describe` and `EnvError.from_io`.
- `src/paths.blood` (`pi_env.paths`): `Platform` (`Linux`, `MacOS`, `Windows`, `Android`), `PiFolders`, `EnvPaths`, `PiInstanceFolders`, `Platform.parse`, `host_platform`, `pi_folders_for`, `env_paths_for`, `pi_instance_folders`, `remote_tools_dir`, `remote_uploads_dir`, plus host helpers `pi_folders_on`, `env_paths_on`, `xdg_config_home`, `xdg_cache_home`, `xdg_data_home`, and `xdg_state_home` matching `upstream-pi/packages/env/docs/platform-paths.json`.
- `src/list_files.blood` (`pi_env.list_files`): `FileKind`, `FileEntry`, `ListFilesOptions`, `ListFilesResult`, `FileEntriesResult`, `list_files`, `list_files_with_options`, `list_file_entries_with_options`, and legacy `LocalExecutionEnv`.
- `src/file_search.blood` (`pi_env.file_search`): `FileMatch`, `search_files`, and stateful `FileSearchSession` (`open`, `query`, `file_count`).
- `src/process.blood` (`pi_env.process`): `CommandOptions`, `ProcessOptions`, `ProcessOutput`, `run_command`, `run_command_with_options` (with timeout and cooperative `CancelToken` cancellation), and `run_command_exec`.
- `src/watch.blood` (`pi_env.watch`): `WatchEventKind`, `WatchEvent`, `SnapshotEntry`, `DirectorySnapshot`, `snapshot_directory`, `snapshot_directory_with_options`, and `diff_snapshots`.
- `src/ssh.blood` (`pi_env.ssh`): `SshTarget`, `parse_ssh_target`, `shell_quote_posix`, `ssh_arguments`, and `build_ssh_argv` (rejecting host/user flag injection and unsafe option paths).
- `src/remote_env.blood` (`pi_env.remote_env`): Algebraic `ExecutionEnv` service (`default LocalExecutionEnv`) exposing `cwd`, `read_bytes`, `write_bytes`, `exists`, `list_files`, and `exec`.
- `src/terminal.blood` (`pi_env.terminal`): `DEFAULT_REPLAY_MAX_BYTES` (4 MiB), `ReplaySlice`, and bounded circular `TerminalReplayBuffer` (`new`, `push`, `push_str`, `snapshot`, `snapshot_from`, `total_bytes`, `dropped_bytes`, `retained_bytes`, `max_bytes`, `clear`).

## Tests

All tests live outside `src/` under `packages/env/scripts/test/`:

- `scripts/test/env_tests.blood`: Unit and real-host integration tests covering every module.
- `scripts/test/paths_conformance_tests.blood`: Conformance suite covering every platform case in `upstream-pi/packages/env/docs/platform-paths.json` plus `remote_tools_dir` and `remote_uploads_dir`.

## Check, lint, and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-p5en-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/env
blood --db "$DB" test packages/env/scripts/test
```
