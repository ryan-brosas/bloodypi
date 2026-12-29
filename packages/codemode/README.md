# pi_codemode

Budgeted Lua 5.1 tool-calling sandbox, tool identifier normalization, TypeScript declaration rendering, and fuzzy tool ranking.

## Purpose and layer

`pi_codemode` sits in the execution, durability, and object-hosting layer of the 12-package workspace (`workspace.blood`). It depends on `pi_ai` for `ToolSpec` types.

## Dependencies and capability grants

`packages/codemode/package.blood` declares three dependencies:

- `pi_ai` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `fuzzy` (`source: .Blood`)
- `lua` (`source: .Blood`)

Functions in `src/*.blood` declare no `needs` capabilities.

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/names.blood`: Identifier helpers `to_codemode_identifier`, `comparable_name`, `find_tool_named`, and `pending_namespace_of`.
- `src/declarations.blood`: TypeScript declaration renderers `schema_to_type`, `schema_to_type_with_max`, `render_tool_signature`, and `render_declarations`.
- `src/ranking.blood`: Fuzzy tool ranking `RankedTool` and `rank_tools`.
- `src/sandbox.blood`: Budgeted sandbox `SandboxLimits`, `OutputKind`, `OutputItem`, `SandboxCall`, `SandboxStep`, `SandboxOutput`, `CodemodeSandbox`, `CodemodeSandbox.new`, `SandboxOutput.push_output`, `CodemodeSandbox.execute_pipeline`, `execute_lua`, and `CodemodeSandbox.execute_lua`.
- `src/codemode_tests.blood`: Unit tests for names, declarations, ranking, and sandbox execution.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/codemode/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_codemode
```
