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

Runtime functions under `src/` declare these `needs` capabilities.

- `http.Client`
- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Process`

## Source map

The package follows [Pi’s MCP source tree](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/mcp/src). Blood keeps the existing public namespaces, including `pi_mcp.stdio_client`, `pi_mcp.http_client` and `pi_mcp.protocol`.

| Blood file | Responsibility |
| --- | --- |
| `src/lib.blood` | Package entry point and `ready` |
| `src/client.blood` | Shared pagination loop, `McpManager`, tool discovery and dispatch |
| `src/config.blood` | `McpServerConfig`, config loading and redacted transport options |
| `src/naming.blood` | Qualified names such as `mcp__demo__search` |
| `src/protocol/types.blood` | Connection state, capabilities, `ListPage<T>`, tool records, resources and results |
| `src/protocol/jsonrpc.blood` | Request encoding, initialization, response matching and JSON-RPC errors |
| `src/protocol/lists.blood` | Cursor encoding, list validation and record decoding |
| `src/protocol/content.blood` | Structured tool content and resource reads |
| `src/transports/stdio.blood` | `PersistentStdioClient` and its child process, framed messages and timeouts |
| `src/transports/streamable_http.blood` | `HttpMcpClient`, headers, protocol versions and session lifecycle |

## Discovery

`list_tools()`, `list_resources()` and `list_resource_templates()` return every page in server order. A first request omits `params`. Later requests pass the server’s exact `nextCursor` string as `params.cursor`. An empty page can still have a continuation. An absent, null or empty cursor ends the list.

To read one page, call `list_tools_page(.None)`, `list_resources_page(.None)` or `list_resource_templates_page(.None)`. Each returns a `ListPage<T>` with `items` and `next_cursor` on success. Pass a present cursor to the same method on the same connection. A repeated cursor, malformed page, failed continuation or more than 1,000 pages fails the full list. An initial method-not-found response for either optional resource method yields an empty list. A resource read requires each entry in `contents` to include a URI and either text or a blob.

## Regression tests

`scripts/test/` holds the test-only batch. `client_tests.blood` checks discovery and the page limit. `protocol_tests.blood` checks JSON-RPC and redaction. `stdio_tests.blood` exercises child process handling. `list_pagination_tests.blood` and `stdio_pagination_tests.blood` verify request and response sequences over HTTP and stdio.

## HTTP version negotiation

The client offers `2025-11-25` in the JSON-RPC `initialize` body. It accepts that revision or `2025-06-18`, `2025-03-26` or `2024-11-05`. Missing and unsupported selections fail initialization. The selected revision supplies the `MCP-Protocol-Version` header for the initialized notification, tool and resource calls, and session deletion. The header is independent of the optional session ID. Each new connection negotiates its own version.

## Check and test

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check packages/mcp/src/lib.blood
blood --db "$DB_DIR" lint packages/mcp
./test.sh blood --db "$DB_DIR" test packages/mcp/scripts/test
```
