# coding-agent examples

Run from the repository root. Shell examples, `rpc_client`, and Lua bloodmode scripts use `./bloodypi` (build it first) or `$BLOODYPI_BIN`.

All Blood SDK examples run completely offline using `pi_ai.providers.faux.FauxServer` and `std.r#test.TempDir` (no network or live API keys required).

## Runner

```bash
packages/coding-agent/examples/run-all.sh
```

Override the binary path with `BLOODYPI_BIN=/path/to/bloodypi`.

## Blood SDK examples (`packages/coding-agent/examples/src/`)

| Example | Mirrors upstream | Shows | Run |
| --- | --- | --- | --- |
| `sdk_01_minimal.blood` | `01-minimal.ts` | Default `SessionRuntime` with `FauxServer` text-delta streaming | `blood run pi_coding_agent_examples.sdk_01_minimal.main` |
| `sdk_02_custom_model.blood` | `02-custom-model.ts` | Model catalog lookup, `completions_model`, `ThinkingLevel.Medium` | `blood run pi_coding_agent_examples.sdk_02_custom_model.main` |
| `sdk_03_custom_prompt.blood` | `03-custom-prompt.ts` | `custom_system_prompt` replacement and `append_system_prompt` | `blood run pi_coding_agent_examples.sdk_03_custom_prompt.main` |
| `sdk_04_skills.blood` | `04-skills.ts` | Global and `extra_skill_paths` `SKILL.md` discovery into `<skills>` | `blood run pi_coding_agent_examples.sdk_04_skills.main` |
| `sdk_05_tools.blood` | `05-tools.ts` | Read-only allowlist and custom `tools_csv` executing `read` | `blood run pi_coding_agent_examples.sdk_05_tools.main` |
| `sdk_06_extensions.blood` | `06-extensions.ts` | `EventBus`, `AgentEvent` callbacks, telemetry, and custom `FileMutationQueue` layer | `blood run pi_coding_agent_examples.sdk_06_extensions.main` |
| `sdk_07_context_files.blood` | `07-context-files.ts` | Ancestor-to-cwd `AGENTS.md` discovery and `include_context_files: false` | `blood run pi_coding_agent_examples.sdk_07_context_files.main` |
| `sdk_08_prompt_templates.blood` | `08-prompt-templates.ts` | Markdown prompt template loading and `/deploy` placeholder expansion | `blood run pi_coding_agent_examples.sdk_08_prompt_templates.main` |
| `sdk_09_api_keys_and_oauth.blood` | `09-api-keys-and-oauth.ts` | `std.Redacted`, `FileCredentialService`, and `MemoryCredentialService` | `blood run pi_coding_agent_examples.sdk_09_api_keys_and_oauth.main` |
| `sdk_10_settings.blood` | `10-settings.ts` | Disk `SettingsManager.load`/`apply_update` and `SettingsManager.in_memory` | `blood run pi_coding_agent_examples.sdk_10_settings.main` |
| `sdk_11_sessions.blood` | `11-sessions.ts` | In-memory, persistent, `list_sessions`, `open_file_strict`, `fork_session`, `export_html` | `blood run pi_coding_agent_examples.sdk_11_sessions.main` |
| `sdk_12_full_control.blood` | `12-full-control.ts` | Zero auto-discovery with explicit model, prompt, tools, session, and key | `blood run pi_coding_agent_examples.sdk_12_full_control.main` |
| `sdk_13_session_runtime.blood` | `13-session-runtime.ts` | `new_session`, `EventBus` rebind, and `switch_session` | `blood run pi_coding_agent_examples.sdk_13_session_runtime.main` |
| `sdk_14_bloodmode_mcp.blood` | `14-codemode-mcp.ts` | `CodemodeMode.On`, `tool_search` activating deferred MCP tool, and `bloodmode` store | `blood run pi_coding_agent_examples.sdk_14_bloodmode_mcp.main` |
| `rpc_client.blood` | RPC client | Spawns `$BLOODYPI_BIN --mode rpc` via `RpcClient` (`get_state`, `set_session_name`, `close`) | `blood run pi_coding_agent_examples.rpc_client.main` |

## Curated bloodmode Lua scripts (`packages/coding-agent/examples/bloodmode/`)

Executed via `bloodypi bloodmode eval "$(cat <file>)" --state-dir "$STATE"` from a target working directory:

| Script | Shows |
| --- | --- |
| `01_repo_audit.lua` | `recall_rank`, `find`, `grep`, `entropy_compact`, and BM25 `memory_put`/`memory_get` |
| `02_batch_transform.lua` | Batch `read`/`edit`/`write` across matching files with manifest output |
| `03_branch_checkpoint.lua` | CAS `mesh_put` advance + stale-version conflict check, `decision_*`, and `memory_search` |

## Standalone and shell examples

| Example | Shows | Run |
| --- | --- | --- |
| `01-config-validation.blood` | Validating `settings.json` and `mcp.json` with `std.json` | `blood run packages/coding-agent/examples/01-config-validation.blood` |
| `02-rpc-client.sh` | NDJSON RPC round trip (`get_state`, `bash`, stats) | `packages/coding-agent/examples/02-rpc-client.sh` |
| `03-bloodmode-script.sh` | Native bloodmode script and mesh key | `packages/coding-agent/examples/03-bloodmode-script.sh` |
| `04-schemas-and-export.sh` | Generated config schemas | `packages/coding-agent/examples/04-schemas-and-export.sh` |
