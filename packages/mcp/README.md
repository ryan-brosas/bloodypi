# pi_mcp

Model Context Protocol (MCP) client package in Blood. It implements JSON-RPC 2.0 framing, schema and content conversion, OAuth 2.1 discovery and sign-in, and persistent stdio, pipe, in-memory, and Streamable HTTP transports. Test fixtures, including a scripted in-memory mock server, live under `scripts/test/`.

## Purpose and layer

`pi_mcp` sits in the provider and protocol layer of the 15-package workspace (`workspace.blood`), alongside `pi_ai`. Downstream packages `pi_agent`, `pi_coding_agent`, and `pi_evals` depend on `pi_mcp`.

## Dependencies and capability grants

`packages/mcp/package.blood` declares three dependencies:

- `pi_schema`
- `pi_ai` (`caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `http` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)

Runtime functions under `src/` declare these `needs` capabilities:

- `http.Client`
- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Net`
- `std.sys.Poll`
- `std.sys.Process`

## Source map

The directory layout matches `upstream-pi/packages/mcp/src`. Existing public namespaces remain stable, including `pi_mcp.types`, `pi_mcp.protocol`, `pi_mcp.client`, `pi_mcp.stdio_client`, and `pi_mcp.http_client`.

### Root modules

| Blood file | Namespace | Responsibility |
| --- | --- | --- |
| `src/lib.blood` | `pi_mcp` | Package entry point and `ready`. |
| `src/client.blood` | `pi_mcp.client` | Transport-agnostic `McpClient`, shared `paginate_all` loop, and `McpManager`. |
| `src/config.blood` | `pi_mcp.client` | `McpServerConfig`, config file loading, and `std.Redacted` transport conversion. |
| `src/config_schema.blood` | `pi_mcp.config_schema` | `pi_schema` definitions and validators for `mcp.json` server entries. |
| `src/naming.blood` | `pi_mcp.naming` | Qualified tool names, segment sanitization, bounded hash names, and server summaries. |
| `src/input_schema.blood` | `pi_mcp.input_schema` | Tool input schema normalization and provider-safe property checks. |
| `src/result_schema.blood` | `pi_mcp.result_schema` | Output schema `$ref` relocation and wrapper schema generation. |
| `src/model_content.blood` | `pi_mcp.model_content` | Conversion from `CallToolResult` to bounded `pi_ai.types.ContentBlock` values. |
| `src/output_limit.blood` | `pi_mcp.output_limit` | UTF-8-safe byte-budget truncation for model-facing tool output. |
| `src/auth_provider.blood` | `pi_mcp.auth_provider` | `McpAuthProvider` service, default noop layer, and `StaticBearerAuthProvider`. |

### Protocol (`src/protocol/`)

| Blood file | Namespace | Responsibility |
| --- | --- | --- |
| `src/protocol/types.blood` | `pi_mcp.types` | Connection state, expanded server capabilities, `ListPage<T>`, tools, annotations, prompts, resources, roots, log levels, and notifications. |
| `src/protocol/jsonrpc.blood` | `pi_mcp.protocol` | JSON-RPC 2.0 encoders and decoders for `initialize`, `ping`, `prompts/*`, `resources/subscribe`, `logging/setLevel`, `roots/list`, progress, and cancellation. |
| `src/protocol/lists.blood` | `pi_mcp.protocol` | Cursor encoding, list page validation, and tool, resource, and template record decoding. |
| `src/protocol/content.blood` | `pi_mcp.protocol` | Tool call results and resource read content decoding. |
| `src/protocol/http_headers.blood` | `pi_mcp.protocol.http_headers` | MCP HTTP header constants, RFC 9110 encoding, `x-mcp-header` parameter mirroring, and mismatch checks. |
| `src/protocol/stateless.blood` | `pi_mcp.protocol.stateless` | Stateless `2026-07-28` wire helpers for `server/discover`, `_meta`, `input_required`, and extensions. |

### Transports (`src/transports/`)

| Blood file | Namespace | Responsibility |
| --- | --- | --- |
| `src/transports/transport.blood` | `pi_mcp.transports.transport` | `TransportKind`, `TransportError`, send options, and the `McpTransport` sum type. |
| `src/transports/lines.blood` | `pi_mcp.transports.lines` | Incremental `JsonRpcLineReader` with LF and CRLF framing, `MAX_LINE_BYTES` guard, and bounded stderr tail. |
| `src/transports/in_memory.blood` | `pi_mcp.transports.in_memory` | Deterministic bidirectional `InMemoryTransport` and `InMemoryEndpoint` backed by `std.sync.Channel<str>`. |
| `src/transports/pipe.blood` | `pi_mcp.transports.pipe` | `PipeTransport` framing JSON-RPC lines over byte buffers or read and write callbacks. |
| `src/transports/stdio.blood` | `pi_mcp.stdio_client` | `PersistentStdioClient` managing one child process across tool, resource, prompt, ping, logging, and cancel calls. |
| `src/transports/streamable_http.blood` | `pi_mcp.http_client` | `HttpMcpClient` with version negotiation, incremental `http.SseParser` SSE streaming (`poll_sse_stream` / `poll_sse_stream_with`), `Last-Event-ID`, `retry` delay capture, and `401` `WWW-Authenticate` surfacing. |

### OAuth (`src/oauth/`)

| Blood file | Namespace | Responsibility |
| --- | --- | --- |
| `src/oauth/types.blood` | `pi_mcp.oauth.types` | RFC 9728 and RFC 8414 metadata, client info, redacted tokens, and pending sign-in state. |
| `src/oauth/errors.blood` | `pi_mcp.oauth.errors` | Typed `McpOAuthError` variants and descriptions. |
| `src/oauth/discovery.blood` | `pi_mcp.oauth.discovery` | `WWW-Authenticate` parsing and well-known protected-resource and authorization-server discovery. |
| `src/oauth/client_settings.blood` | `pi_mcp.oauth.client_settings` | CIMD client ID checks, loopback defaults, and RFC 7591 dynamic client registration. |
| `src/oauth/flow.blood` | `pi_mcp.oauth.flow` | PKCE S256 authorization URLs with RFC 8707 resource indicators, code exchange, and token refresh. |
| `src/oauth/callback.blood` | `pi_mcp.oauth.callback` | OAuth callback URL parsing and escaped HTML response rendering. |
| `src/oauth/loopback.blood` | `pi_mcp.oauth.loopback` | Loopback `127.0.0.1` callback TCP listener with timeout and cancellation support. |
| `src/oauth/sign_in.blood` | `pi_mcp.oauth.sign_in` | Store-backed two-step sign-in start and state-validated completion. |
| `src/oauth/provider.blood` | `pi_mcp.oauth.provider` | `McpOAuthProvider`, `McpOAuthStateStore`, `MemoryOAuthStateStore`, and `McpOAuthServerStore`. |
| `src/oauth/auth_provider.blood` | `pi_mcp.oauth.auth_provider` | `create_mcp_auth_provider` bridging `McpOAuthProvider` to `McpAuthProvider`. |

### Testing (`scripts/test/`)

`packages/mcp/src/` is strictly runtime-only. `scripts/test/` holds the test-only batch and shared test fixtures:

- `scripts/test/helpers.blood`: Shared persistent stdio test script helper.
- `scripts/test/mock_server_tests.blood`: Scripted `MockMcpServer` (`pi_mcp.tests.mock_server`) serving `initialize`, `ping`, paginated `tools/list`, `tools/call`, `resources/list`, `resources/templates/list`, `resources/read`, `resources/subscribe`, `resources/unsubscribe`, paginated `prompts/list`, `prompts/get`, `logging/setLevel`, and `notifications/cancelled` over `InMemoryEndpoint`, plus mock server error-path tests.
- `scripts/test/client_tests.blood`: Persistent stdio reuse, `McpManager` dispatch, and the 1,000-page limit.
- `scripts/test/protocol_tests.blood`: Redaction, structured results, and JSON-RPC response ID matching.
- `scripts/test/stdio_tests.blood`: Stdio child process environment overlay, chunked framing, deadlines, and ID collision handling.
- `scripts/test/list_pagination_tests.blood`: HTTP cursor pagination, duplicate cursor detection, and optional resource fallbacks.
- `scripts/test/stdio_pagination_tests.blood`: Persistent stdio cursor pagination and wire request verification.
- `scripts/test/transport_client_tests.blood`: `JsonRpcLineReader`, `PipeTransport`, `InMemoryTransport`, `MockMcpServer`, protocol codecs, loopback SSE with `Last-Event-ID` and `retry`, and `401` `WWW-Authenticate` challenge surfacing.
- `scripts/test/schema_naming_tests.blood`: Naming bounds, config, input, and output schemas, output truncation, model content conversion, and auth providers.
- `scripts/test/stateless_tests.blood`: HTTP header mirroring and stateless `2026-07-28` wire codecs.
- `scripts/test/oauth_tests.blood`: OAuth discovery, RFC 7591 registration, PKCE sign-in, loopback callback capture, and serialized refresh.
- `scripts/test/mcp_client_parity_tests.blood`: `McpClient` lifecycle, `server/discover`, `input_required`, `-32020` retry, cancellation, and subscriptions.
- `scripts/test/config_content_parity_tests.blood`: Open config validation, `20 KiB` output truncation, and binary resource content conversion.
- `scripts/test/transport_parity_tests.blood`: Stdio process-group cleanup, Streamable HTTP auth retries (`401` and `403 insufficient_scope`), POST SSE `Last-Event-ID` resumption, and JSON-RPC batch response handling.
- `scripts/test/fuzz_tests.blood`: Fuzz targets for line framing, JSON-RPC, HTTP headers, input schema normalization, and result schema `$ref` relocation.

## Discovery

`list_tools()`, `list_resources()`, `list_resource_templates()`, and `list_prompts()` follow `nextCursor` across every page in server order. The first request omits `params`. Later requests pass the server's exact `nextCursor` string as `params.cursor`. An empty page can still return a continuation cursor. An absent, null, or empty cursor ends pagination.

To read one page, call `list_tools_page(.None)`, `list_resources_page(.None)`, `list_resource_templates_page(.None)`, or `list_prompts_page(.None)`. Each returns a `ListPage<T>` with `items` and `next_cursor`. A repeated cursor, malformed entry, failed continuation, or more than 1,000 pages fails the list. An initial `-32601` method-not-found response for optional resource or prompt methods returns an empty list. A resource read requires each entry in `contents` to include a URI and either text or a blob.

## HTTP version negotiation and SSE

`HttpMcpClient.connect()` offers `2025-11-25` in the JSON-RPC `initialize` body. It accepts `2025-11-25`, `2025-06-18`, `2025-03-26`, or `2024-11-05`. Missing and unsupported values fail initialization. The negotiated value sets the `MCP-Protocol-Version` header on subsequent requests and session deletion.

When the server responds with `Content-Type: text/event-stream`, `HttpMcpClient` parses events through `http.SseParser`, updates `last_event_id` and `reconnect_delay_ms` from `id:` and `retry:` fields, records server notifications, resumes dropped stateful POST SSE streams via `GET` with `Last-Event-ID`, and returns the matching JSON-RPC response. On HTTP `401` or `403`, `HttpMcpClient` transitions to `.NeedsAuth` and stores the `WWW-Authenticate` header in `last_auth_challenge`.

## Check and test

Run verification from the repository root with an isolated Blood store directory:

```bash
export TMPDIR=/var/tmp
DB_DIR=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB_DIR" check
blood --db "$DB_DIR" lint packages/mcp
blood --db "$DB_DIR" test packages/mcp/scripts/test
```
