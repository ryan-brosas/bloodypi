# pi_mcp

Model Context Protocol (MCP) client supporting persistent stdio child processes, HTTP transport with `std.Redacted` credentials, JSON-RPC 2.0 tool execution, and MCP resource access.

## Purpose and layer

`pi_mcp` sits in the provider and protocol layer of the 15-package workspace (`workspace.blood`), alongside `pi_ai`. It is consumed by `pi_agent`, `pi_coding_agent`, and `pi_evals`.

## Dependencies and capability grants

`packages/mcp/package.blood` declares five dependencies:

- `pi_ai` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `mcp` (`source: .Blood`)
- `mcp.stdio` (`source: .Blood`, `caps: [.Stdio]`)
- `jsonrpc` (`source: .Blood`)
- `http` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)

Functions in `src/*.blood` declare the following `needs` capabilities:

- `http.Client`
- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Process`

## Concept-first module layout

| File | Concept and key exports |
| --- | --- |
| `src/lib.blood` | Package root exporting `ready` |
| `src/types.blood` | Core types and secret containers: `McpSecretPair` (`std.Redacted<str>`), `McpServerState`, `SecureTransport`, `SecureServerConfig`, `McpServerCapabilities`, `McpToolRecord`, `McpResource`, `McpResourceTemplate`, `McpResourceContent`, `ReadResourceResult`, and `CallToolResult` |
| `src/protocol.blood` | JSON-RPC 2.0 encoding and response decoding: `RpcParseError`, `format_qualified_tool_name`, `build_rpc_request`, `build_rpc_notification`, `initialize_params_json`, `parse_initialize_capabilities`, `parse_tools_list`, `parse_call_tool_result`, `parse_resources_list`, `parse_resource_templates_list`, `parse_read_resource_result`, and `extract_json_from_sse_or_body` |
| `src/stdio_client.blood` | Persistent stdio child transport (`StdioConnectSpec`, `PersistentStdioClient`) keeping one child process alive across calls with `spawn_count`, `child_pid`, `is_alive`, `reconnect`, `list_tools`, `call_tool`, resource methods, and `shutdown` |
| `src/http_client.blood` | HTTP MCP transport (`HttpConnectSpec`, `HttpMcpClient`) with `std.Redacted` headers, session tracking, `list_tools`, `call_tool`, resource methods, and `shutdown` |
| `src/client.blood` | Legacy-compatible manager (`McpTransport`, `McpServerConfig`, `McpToolEntry`, `McpManager`, `load_mcp_configs`, `qualified_tool_name`, `call_tool`, `call_tool_structured`, `shutdown`) |
| `src/mcp_pkg_tests.blood` | Unit and real-process tests for persistent stdio reuse, HTTP headers, protocol parsing, and resources |

## HTTP version negotiation

The client offers `2025-11-25` in the JSON-RPC `initialize` body. It accepts that revision or `2025-06-18`, `2025-03-26` or `2024-11-05`. Missing and unsupported selections fail initialization. The selected revision supplies the `MCP-Protocol-Version` header for the initialized notification, tool and resource calls, and session deletion. The header is independent of the optional session ID. Each new connection negotiates its own version.

## Check and test

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check packages/mcp/src/lib.blood
blood --db "$DB_DIR" lint packages/mcp
blood --db "$DB_DIR" test -k pi_mcp
```
