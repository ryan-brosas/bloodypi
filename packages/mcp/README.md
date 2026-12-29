# pi_mcp

Model Context Protocol (MCP) client supporting stdio and HTTP transports, server discovery, and tool execution.

## Purpose and layer

`pi_mcp` sits in the provider and protocol layer of the 12-package workspace (`workspace.blood`), alongside `pi_ai`. It is consumed by `pi_agent`, `pi_coding_agent`, and `pi_evals`.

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

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/client.blood`: MCP transport, discovery, and manager types `McpTransport`, `McpServerConfig`, `McpToolEntry`, `McpManager`, `McpManager.new`, `McpManager.disabled`, `McpManager.from_configs`, `qualified_tool_name`, `load_mcp_configs`, `McpManager.connect_all`, `McpManager.load_and_connect`, `McpManager.specs`, `McpManager.has_tool`, `McpManager.call_tool`, and `McpManager.shutdown`.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/mcp/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_mcp
```
