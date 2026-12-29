# pi_env

Platform directory resolution, `.gitignore`-aware file listing, fuzzy file search, and subprocess execution.

## Purpose and layer

`pi_env` sits in the foundational layer of the 12-package workspace (`workspace.blood`). It has no internal `pi_*` dependencies and is used by `pi_coding_agent`.

## Dependencies and capability grants

`packages/env/package.blood` declares two Blood stdlib dependencies:

- `walk` (`source: .Blood`, `caps: [.Env, .Fs]`, `allow_ffi: true`)
- `fuzzy` (`source: .Blood`)

Functions in `src/*.blood` declare the following `needs` capabilities:

- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Process`

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/paths.blood`: Folder resolution types and helpers `PiFolders`, `EnvPaths`, `pi_folders_on`, `env_paths_on`, `xdg_config_home`, `xdg_cache_home`, `xdg_data_home`, and `xdg_state_home`.
- `src/list_files.blood`: Directory walking types and functions `FileKind`, `FileEntry`, `LocalExecutionEnv`, `LocalExecutionEnv.new`, `LocalExecutionEnv.list`, and `list_files`.
- `src/file_search.blood`: Fuzzy path ranking type and entry point `FileMatch` and `search_files`.
- `src/process.blood`: Subprocess execution types and helper `ProcessOptions`, `ProcessOutput`, and `run_command`.
- `src/env_tests.blood`: Integration tests for `paths`, `list_files`, `file_search`, and `process`.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/env/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_env
```
