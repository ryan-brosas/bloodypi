#!/usr/bin/env python3
"""MCP client conformance baseline harness for BloodyPi.

Mirrors upstream-pi/packages/coding-agent/test/mcp-conformance/{run.ts,client.ts,baseline.json}.

Default offline mode runs a real local Python MCP scenario server across protocol
revisions 2025-03-26, 2025-06-18, and 2025-11-25 (Streamable HTTP + stdio transport)
against --bin ./bloodypi in isolated tempdirs (never touching ~/.bloodypi), comparing
every check against scripts/mcp-conformance-baseline.json.

Pass --official (when network is enabled) to invoke the official
@modelcontextprotocol/conformance@0.2.0-alpha.11 runner via npx.

Usage:
  run-mcp-conformance.py [--bin ./bloodypi] [--baseline PATH] [--update-baseline]
                         [--verbose] [--official] [--mode VER] [--scenario NAME]
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import pathlib
import socketserver
import subprocess
import sys
import tempfile
import threading
from dataclasses import dataclass, field
from typing import Any

CONFORMANCE_PACKAGE = "@modelcontextprotocol/conformance@0.2.0-alpha.11"
MODES = ("2025-03-26", "2025-06-18", "2025-11-25")
SECRET_VALUE = "conformance-secret-value-42"

DRAFT_2020_12_INPUT_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "$defs": {
        "Item": {
            "$anchor": "itemAnchor",
            "type": "object",
            "properties": {
                "name": {"type": "string", "minLength": 1},
                "count": {"type": "integer", "minimum": 0},
            },
            "required": ["name"],
            "additionalProperties": False,
        }
    },
    "properties": {
        "item": {"$ref": "#/$defs/Item"},
        "mode": {"oneOf": [{"const": "fast"}, {"const": "full"}]},
    },
    "required": ["item"],
    "if": {"properties": {"mode": {"const": "full"}}},
    "then": {"required": ["item", "mode"]},
    "additionalProperties": False,
}


@dataclass
class ScenarioResult:
    mode: str
    scenario: str
    checks: dict[str, str] = field(default_factory=dict)  # id -> "pass" | "fail"
    messages: dict[str, str] = field(default_factory=dict)

    def record(self, check_id: str, passed: bool, message: str = "") -> None:
        status = "pass" if passed else "fail"
        if self.checks.get(check_id) != "fail":
            self.checks[check_id] = status
        if not passed and message and check_id not in self.messages:
            self.messages[check_id] = message


def make_tools_list_payload() -> dict[str, Any]:
    return {
        "tools": [
            {
                "name": "add",
                "description": "Add two numbers",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "a": {"type": "number"},
                        "b": {"type": "number"},
                    },
                    "required": ["a", "b"],
                },
            },
            {
                "name": "fail_tool",
                "description": "Always returns isError=true",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "schema_echo",
                "description": "Echoes a Draft 2020-12 structured payload",
                "inputSchema": DRAFT_2020_12_INPUT_SCHEMA,
            },
        ]
    }


def make_resources_list_payload(prefix: str) -> dict[str, Any]:
    uri = f"test://{prefix}"
    return {
        "resources": [
            {
                "uri": uri,
                "name": f"{prefix}-resource",
                "description": "Conformance test resource",
                "mimeType": "text/plain",
            }
        ]
    }


def handle_mcp_rpc(
    req: dict[str, Any],
    spec_version: str,
    resource_prefix: str,
    resource_text: str,
) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") if isinstance(req.get("params"), dict) else {}

    if method == "notifications/initialized" or req_id is None:
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": spec_version,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                },
                "serverInfo": {"name": "bloodypi-conformance-server", "version": "1.0.0"},
                "instructions": f"Conformance server ({spec_version})",
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": make_tools_list_payload()}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        if name == "add":
            a = args.get("a", 0)
            b = args.get("b", 0)
            total = a + b
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": str(total)}],
                    "isError": False,
                },
            }
        if name == "fail_tool":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": "intentional conformance failure"}],
                    "isError": True,
                },
            }
        if name == "schema_echo":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(args, sort_keys=True)}],
                    "isError": False,
                },
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32602, "message": f"Unknown tool: {name}"},
        }

    if method == "resources/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": make_resources_list_payload(resource_prefix),
        }

    if method == "resources/templates/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resourceTemplates": []}}

    if method == "resources/read":
        uri = params.get("uri")
        expected_uri = f"test://{resource_prefix}"
        if uri == expected_uri:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "contents": [
                        {
                            "uri": expected_uri,
                            "mimeType": "text/plain",
                            "text": resource_text,
                        }
                    ]
                },
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32002, "message": f"Resource not found: {uri}"},
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_stdio_server(spec_version: str, trace_file: str | None) -> int:
    trace: dict[str, Any] = {
        "spec_version": spec_version,
        "methods": [],
        "initialize_params": None,
        "stdio_secret_seen": os.environ.get("STDIO_SECRET") == SECRET_VALUE,
    }
    try:
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except ValueError:
                continue
            if not isinstance(req, dict):
                continue
            method = req.get("method")
            if isinstance(method, str):
                trace["methods"].append(method)
                if method == "initialize":
                    trace["initialize_params"] = req.get("params")
            resp = handle_mcp_rpc(
                req,
                spec_version=spec_version,
                resource_prefix="stdio-doc",
                resource_text="hello-from-stdio-resource",
            )
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
    finally:
        if trace_file:
            pathlib.Path(trace_file).write_text(json.dumps(trace), encoding="utf-8")
    return 0


class ConformanceHttpServer:
    """Local Streamable HTTP MCP server recording wire requests for assertions."""

    def __init__(self, spec_version: str):
        self.spec_version = spec_version
        self.session_id = f"sess-{spec_version}"
        self.lock = threading.Lock()
        self.requests: list[dict[str, Any]] = []
        self.deletes: list[dict[str, Any]] = []

        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(length).decode("utf-8", errors="replace")
                headers_lower = {k.lower(): v for k, v in self.headers.items()}

                if self.path == "/auth-required":
                    with outer.lock:
                        outer.requests.append({"path": self.path, "headers": headers_lower, "body": raw_body})
                    self.send_response(401)
                    self.send_header("WWW-Authenticate", 'Bearer realm="conformance"')
                    self.send_header("Content-Type", "application/json")
                    body = b'{"error":"unauthorized"}'
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return

                if self.path == "/server-error":
                    with outer.lock:
                        outer.requests.append({"path": self.path, "headers": headers_lower, "body": raw_body})
                    self.send_response(500)
                    self.send_header("Content-Type", "text/plain")
                    body = b"internal conformance error"
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return

                try:
                    req = json.loads(raw_body)
                except ValueError:
                    self.send_response(400)
                    self.end_headers()
                    return

                with outer.lock:
                    outer.requests.append({"path": self.path, "headers": headers_lower, "rpc": req})

                resp = handle_mcp_rpc(
                    req,
                    spec_version=outer.spec_version,
                    resource_prefix="greeting",
                    resource_text="hello-from-mcp-resource",
                )
                if resp is None:
                    self.send_response(202)
                    self.send_header("Mcp-Session-Id", outer.session_id)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return

                payload = json.dumps(resp).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Mcp-Session-Id", outer.session_id)
                self.send_header("MCP-Protocol-Version", outer.spec_version)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_DELETE(self) -> None:
                headers_lower = {k.lower(): v for k, v in self.headers.items()}
                with outer.lock:
                    outer.deletes.append({"path": self.path, "headers": headers_lower})
                self.send_response(204)
                self.end_headers()

        class ReusableThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True
            allow_reuse_address = True

        self._server = ReusableThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    def reset_trace(self) -> None:
        with self.lock:
            self.requests.clear()
            self.deletes.clear()

    def snapshot(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        with self.lock:
            return list(self.requests), list(self.deletes)


def run_bloodypi(
    bin_path: pathlib.Path,
    args: list[str],
    mcp_config: dict[str, Any],
    extra_env: dict[str, str] | None = None,
    verbose: bool = False,
) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory(prefix="bloodypi-mcp-conf-") as tmp:
        tmp_dir = pathlib.Path(tmp)
        home_dir = tmp_dir / "home"
        agent_dir = tmp_dir / "agent"
        cwd_dir = tmp_dir / "cwd"
        (cwd_dir / ".bloodypi").mkdir(parents=True)
        home_dir.mkdir()
        agent_dir.mkdir()
        (agent_dir / "settings.json").write_text(
            json.dumps({"defaultProjectTrust": "trust"}),
            encoding="utf-8",
        )
        (cwd_dir / ".bloodypi" / "mcp.json").write_text(
            json.dumps(mcp_config),
            encoding="utf-8",
        )

        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(home_dir),
            "BLOODYPI_AGENT_DIR": str(agent_dir),
            "PI_CODING_AGENT_DIR": str(agent_dir),
            "TERM": "dumb",
            "NO_COLOR": "1",
        }
        if extra_env:
            env.update(extra_env)

        proc = subprocess.run(
            [str(bin_path), "--agent-dir", str(agent_dir), *args],
            cwd=cwd_dir,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if verbose and proc.stderr.strip():
            sys.stderr.write(f"[bloodypi {' '.join(args)} stderr]\n{proc.stderr}\n")
        return proc


def run_offline_scenarios_for_mode(
    mode: str,
    bin_path: pathlib.Path,
    scenario_filter: str | None,
    verbose: bool,
) -> list[ScenarioResult]:
    results: list[ScenarioResult] = []
    srv = ConformanceHttpServer(mode)
    srv.start()
    try:
        mcp_url = f"{srv.base_url}/mcp"
        base_cfg = {"mcpServers": {"conf": {"url": mcp_url}}}

        def wanted(name: str) -> bool:
            return scenario_filter is None or scenario_filter == name

        # 1. http/initialize
        if wanted("http/initialize"):
            srv.reset_trace()
            res = ScenarioResult(mode=mode, scenario="http/initialize")
            proc = run_bloodypi(bin_path, ["mcp", "status"], base_cfg, verbose=verbose)
            reqs, deletes = srv.snapshot()
            combined = proc.stdout + proc.stderr
            res.record(
                "bloodypi-client",
                proc.returncode == 0 and "conf" in combined and "ready" in combined.lower(),
                f"rc={proc.returncode} out={combined.strip()[:200]}",
            )
            init_reqs = [r for r in reqs if isinstance(r.get("rpc"), dict) and r["rpc"].get("method") == "initialize"]
            notif_reqs = [
                r
                for r in reqs
                if isinstance(r.get("rpc"), dict) and r["rpc"].get("method") == "notifications/initialized"
            ]
            init_ok = False
            if init_reqs:
                params = init_reqs[0]["rpc"].get("params") or {}
                init_ok = (
                    params.get("protocolVersion") == "2025-11-25"
                    and "mcp-protocol-version" not in init_reqs[0]["headers"]
                    and isinstance(params.get("clientInfo"), dict)
                    and bool(notif_reqs)
                )
            res.record("mcp-client-initialization", init_ok, "missing valid initialize + notifications/initialized")

            accept_ok = bool(init_reqs) and (
                "application/json" in init_reqs[0]["headers"].get("accept", "")
                and "text/event-stream" in init_reqs[0]["headers"].get("accept", "")
            )
            res.record("mcp-accept-header", accept_ok, "Accept header missing application/json or text/event-stream")

            sid_on_notif = bool(notif_reqs) and notif_reqs[0]["headers"].get("mcp-session-id") == srv.session_id
            sid_on_delete = bool(deletes) and deletes[0]["headers"].get("mcp-session-id") == srv.session_id
            res.record(
                "mcp-session-id-propagated",
                sid_on_notif and sid_on_delete,
                f"notif_sid={sid_on_notif} delete_sid={sid_on_delete}",
            )

            if mode in ("2025-06-18", "2025-11-25"):
                post_init = [
                    r
                    for r in reqs
                    if isinstance(r.get("rpc"), dict) and r["rpc"].get("method") != "initialize"
                ]
                # A fixed version would pass a presence-only check but break negotiation.
                has_ver_hdr = bool(post_init and deletes) and all(
                    r["headers"].get("mcp-protocol-version") == mode for r in post_init + deletes
                )
                res.record(
                    "mcp-protocol-version-header",
                    has_ver_hdr,
                    f"expected MCP-Protocol-Version {mode} on every subsequent POST and session DELETE",
                )
            results.append(res)

        # 2. http/tools_call
        if wanted("http/tools_call"):
            srv.reset_trace()
            res = ScenarioResult(mode=mode, scenario="http/tools_call")
            p_tools = run_bloodypi(bin_path, ["mcp", "tools"], base_cfg, verbose=verbose)
            p_add = run_bloodypi(
                bin_path,
                ["mcp", "call", "mcp__conf__add", '{"a":2,"b":3}'],
                base_cfg,
                verbose=verbose,
            )
            p_fail = run_bloodypi(
                bin_path,
                ["mcp", "call", "mcp__conf__fail_tool", "{}"],
                base_cfg,
                verbose=verbose,
            )
            reqs, _ = srv.snapshot()
            listed_ok = (
                p_tools.returncode == 0
                and "mcp__conf__add" in p_tools.stdout
                and "mcp__conf__fail_tool" in p_tools.stdout
            )
            add_ok = p_add.returncode == 0 and "5" in p_add.stdout
            fail_combined = p_fail.stdout + p_fail.stderr
            fail_ok = (p_fail.returncode != 0 or "error" in fail_combined.lower()) and (
                "intentional conformance failure" in fail_combined
            )
            add_wired = any(
                isinstance(r.get("rpc"), dict)
                and r["rpc"].get("method") == "tools/call"
                and (r["rpc"].get("params") or {}).get("name") == "add"
                for r in reqs
            )
            res.record("bloodypi-client", listed_ok and add_ok, f"tools_rc={p_tools.returncode} add_rc={p_add.returncode}")
            res.record("tools-list-discovered", listed_ok, p_tools.stdout.strip()[:200])
            res.record("tool-add-numbers", add_ok and add_wired, p_add.stdout.strip()[:200])
            res.record("tool-is-error-surfaced", fail_ok, f"rc={p_fail.returncode} out={fail_combined.strip()[:200]}")
            results.append(res)

        # 3. http/json_schema_2020_12
        if wanted("http/json_schema_2020_12"):
            srv.reset_trace()
            res = ScenarioResult(mode=mode, scenario="http/json_schema_2020_12")
            p_tools = run_bloodypi(bin_path, ["mcp", "tools"], base_cfg, verbose=verbose)
            p_call = run_bloodypi(
                bin_path,
                ["mcp", "call", "mcp__conf__schema_echo", '{"item":{"name":"ok","count":2},"mode":"full"}'],
                base_cfg,
                verbose=verbose,
            )
            found = p_tools.returncode == 0 and "mcp__conf__schema_echo" in p_tools.stdout
            echoed = p_call.returncode == 0 and '"name": "ok"' in p_call.stdout and '"mode": "full"' in p_call.stdout
            res.record("bloodypi-client", found and echoed, f"found={found} call_rc={p_call.returncode}")
            res.record("json-schema-2020-12-tool-found", found, p_tools.stdout.strip()[:200])
            res.record("json-schema-2020-12-call-completed", echoed, p_call.stdout.strip()[:200])
            res.record("json-schema-2020-12-wire-schema-accepted", found and echoed, "Draft 2020-12 inputSchema rejected")
            results.append(res)

        # 4. http/resources
        if wanted("http/resources"):
            srv.reset_trace()
            res = ScenarioResult(mode=mode, scenario="http/resources")
            p_list = run_bloodypi(bin_path, ["mcp", "resources"], base_cfg, verbose=verbose)
            p_read = run_bloodypi(
                bin_path,
                ["mcp", "call", "read_mcp_resource", '{"server":"conf","uri":"test://greeting"}'],
                base_cfg,
                verbose=verbose,
            )
            list_ok = p_list.returncode == 0 and "test://greeting" in p_list.stdout
            read_ok = p_read.returncode == 0 and "hello-from-mcp-resource" in p_read.stdout
            res.record("bloodypi-client", list_ok and read_ok, f"list_rc={p_list.returncode} read_rc={p_read.returncode}")
            res.record("resources-list-discovered", list_ok, p_list.stdout.strip()[:200])
            res.record("resources-read-content", read_ok, p_read.stdout.strip()[:200])
            results.append(res)

        # 5. http/headers_and_redaction
        if wanted("http/headers_and_redaction"):
            srv.reset_trace()
            res = ScenarioResult(mode=mode, scenario="http/headers_and_redaction")
            hdr_cfg = {
                "mcpServers": {
                    "conf": {
                        "url": mcp_url,
                        "headers": {"X-Api-Token": "${CONFORMANCE_SECRET}"},
                    }
                }
            }
            p_list = run_bloodypi(
                bin_path,
                ["mcp", "list"],
                hdr_cfg,
                extra_env={"CONFORMANCE_SECRET": SECRET_VALUE},
                verbose=verbose,
            )
            p_status = run_bloodypi(
                bin_path,
                ["mcp", "status"],
                hdr_cfg,
                extra_env={"CONFORMANCE_SECRET": SECRET_VALUE},
                verbose=verbose,
            )
            reqs, _ = srv.snapshot()
            header_sent = any(r["headers"].get("x-api-token") == SECRET_VALUE for r in reqs)
            no_leak_list = SECRET_VALUE not in (p_list.stdout + p_list.stderr)
            no_leak_status = SECRET_VALUE not in (p_status.stdout + p_status.stderr)
            res.record("bloodypi-client", p_list.returncode == 0 and p_status.returncode == 0)
            res.record("custom-header-sent", header_sent, "server did not receive interpolated X-Api-Token")
            res.record("secret-redacted-in-list", no_leak_list, "secret leaked in mcp list output")
            res.record("secret-redacted-in-status", no_leak_status, "secret leaked in mcp status output")
            results.append(res)

        # 6. http/error_surfacing
        if wanted("http/error_surfacing"):
            srv.reset_trace()
            res = ScenarioResult(mode=mode, scenario="http/error_surfacing")
            err_cfg = {
                "mcpServers": {
                    "auth_srv": {"url": f"{srv.base_url}/auth-required"},
                    "err_srv": {"url": f"{srv.base_url}/server-error"},
                }
            }
            p_status = run_bloodypi(bin_path, ["mcp", "status"], err_cfg, verbose=verbose)
            combined = p_status.stdout + p_status.stderr
            lower = combined.lower()
            auth_ok = "auth_srv" in combined and ("needs_auth" in lower or "auth" in lower or "401" in lower)
            err_ok = "err_srv" in combined and ("failed" in lower or "500" in lower)
            res.record("bloodypi-client", p_status.returncode == 0, f"rc={p_status.returncode}")
            res.record("http-401-needs-auth-surfaced", auth_ok, combined.strip()[:300])
            res.record("http-500-failure-surfaced", err_ok, combined.strip()[:300])
            results.append(res)

        # 7. http/deferred_namespace
        if wanted("http/deferred_namespace"):
            srv.reset_trace()
            res = ScenarioResult(mode=mode, scenario="http/deferred_namespace")
            def_cfg = {
                "mcpServers": {
                    "deferred_ns": {
                        "url": mcp_url,
                        "exposure": "deferred",
                        "aliases": ["defalias"],
                    }
                }
            }
            p_list = run_bloodypi(bin_path, ["mcp", "list"], def_cfg, verbose=verbose)
            p_tools = run_bloodypi(bin_path, ["mcp", "tools", "deferred_ns"], def_cfg, verbose=verbose)
            p_call = run_bloodypi(
                bin_path,
                ["mcp", "call", "mcp__deferred_ns__add", '{"a":4,"b":6}'],
                def_cfg,
                verbose=verbose,
            )
            listed_ok = p_list.returncode == 0 and "exposure=deferred" in p_list.stdout
            tools_ok = p_tools.returncode == 0 and "mcp__deferred_ns__add" in p_tools.stdout
            call_ok = p_call.returncode == 0 and "10" in p_call.stdout
            res.record("bloodypi-client", listed_ok and tools_ok and call_ok)
            res.record("deferred-exposure-listed", listed_ok, p_list.stdout.strip()[:200])
            res.record("deferred-tools-discoverable", tools_ok, p_tools.stdout.strip()[:200])
            res.record("deferred-tool-callable", call_ok, p_call.stdout.strip()[:200])
            results.append(res)

        # 8. stdio/lifecycle_and_tools
        if wanted("stdio/lifecycle_and_tools"):
            res = ScenarioResult(mode=mode, scenario="stdio/lifecycle_and_tools")
            with tempfile.TemporaryDirectory(prefix="bloodypi-stdio-trace-") as tdir:
                trace_path = str(pathlib.Path(tdir) / "trace.json")
                stdio_cfg = {
                    "mcpServers": {
                        "stdio_conf": {
                            "command": sys.executable,
                            "args": [
                                str(pathlib.Path(__file__).resolve()),
                                "--stdio-server",
                                "--spec-version",
                                mode,
                                "--trace-file",
                                trace_path,
                            ],
                            "env": {"STDIO_SECRET": "${CONFORMANCE_SECRET}"},
                        }
                    }
                }
                env_secret = {"CONFORMANCE_SECRET": SECRET_VALUE}
                p_list = run_bloodypi(bin_path, ["mcp", "list"], stdio_cfg, extra_env=env_secret, verbose=verbose)
                p_status = run_bloodypi(bin_path, ["mcp", "status"], stdio_cfg, extra_env=env_secret, verbose=verbose)
                p_add = run_bloodypi(
                    bin_path,
                    ["mcp", "call", "mcp__stdio_conf__add", '{"a":7,"b":8}'],
                    stdio_cfg,
                    extra_env=env_secret,
                    verbose=verbose,
                )
                p_fail = run_bloodypi(
                    bin_path,
                    ["mcp", "call", "mcp__stdio_conf__fail_tool", "{}"],
                    stdio_cfg,
                    extra_env=env_secret,
                    verbose=verbose,
                )
                p_res_list = run_bloodypi(
                    bin_path, ["mcp", "resources"], stdio_cfg, extra_env=env_secret, verbose=verbose
                )
                p_res_read = run_bloodypi(
                    bin_path,
                    ["mcp", "call", "read_mcp_resource", '{"server":"stdio_conf","uri":"test://stdio-doc"}'],
                    stdio_cfg,
                    extra_env=env_secret,
                    verbose=verbose,
                )

                trace_data: dict[str, Any] = {}
                if os.path.isfile(trace_path):
                    trace_data = json.loads(pathlib.Path(trace_path).read_text(encoding="utf-8"))

                methods = trace_data.get("methods", [])
                init_ok = "initialize" in methods and "notifications/initialized" in methods
                add_ok = p_add.returncode == 0 and "15" in p_add.stdout
                fail_combined = p_fail.stdout + p_fail.stderr
                fail_ok = (p_fail.returncode != 0 or "error" in fail_combined.lower()) and (
                    "intentional conformance failure" in fail_combined
                )
                res_ok = (
                    p_res_list.returncode == 0
                    and "test://stdio-doc" in p_res_list.stdout
                    and p_res_read.returncode == 0
                    and "hello-from-stdio-resource" in p_res_read.stdout
                )
                secret_ok = (
                    trace_data.get("stdio_secret_seen") is True
                    and SECRET_VALUE not in (p_list.stdout + p_list.stderr)
                    and SECRET_VALUE not in (p_status.stdout + p_status.stderr)
                )
                res.record("bloodypi-client", p_status.returncode == 0 and add_ok and res_ok)
                res.record("stdio-initialize-handshake", init_ok, f"methods={methods}")
                res.record("stdio-tools-list-and-call", add_ok, p_add.stdout.strip()[:200])
                res.record("stdio-tool-is-error-surfaced", fail_ok, fail_combined.strip()[:200])
                res.record("stdio-resources-list-and-read", res_ok, p_res_read.stdout.strip()[:200])
                res.record("stdio-env-secret-passed-and-redacted", secret_ok, f"seen={trace_data.get('stdio_secret_seen')}")
            results.append(res)
    finally:
        srv.stop()

    return results


def run_official_conformance(
    bin_path: pathlib.Path,
    modes: list[str],
    scenario_filter: str | None,
    verbose: bool,
) -> list[ScenarioResult]:
    """Run the official npm @modelcontextprotocol/conformance suite via npx (requires network)."""
    results: list[ScenarioResult] = []
    env = dict(os.environ)
    env["npm_config_ignore_scripts"] = "true"
    env["npm_config_yes"] = "true"

    with tempfile.TemporaryDirectory(prefix="bloodypi-mcp-official-") as work_dir:
        work_path = pathlib.Path(work_dir)
        launcher = work_path / "run-bloodypi-client.sh"
        launcher.write_text(
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            'URL="${1:?missing server url}"\n'
            'TMP=$(mktemp -d /var/tmp/bloodypi-official-XXXX)\n'
            'trap \'rm -rf "$TMP"\' EXIT\n'
            'mkdir -p "$TMP/agent" "$TMP/cwd/.bloodypi"\n'
            'printf \'{"defaultProjectTrust":"trust"}\\n\' > "$TMP/agent/settings.json"\n'
            'printf \'{"mcpServers":{"target":{"url":"%s"}}}\\n\' "$URL" > "$TMP/cwd/.bloodypi/mcp.json"\n'
            f'cd "$TMP/cwd" && HOME="$TMP" BLOODYPI_AGENT_DIR="$TMP/agent" "{bin_path}" --agent-dir "$TMP/agent" mcp status\n',
            encoding="utf-8",
        )
        launcher.chmod(0o755)

        for mode in modes:
            list_proc = subprocess.run(
                ["npx", "--yes", CONFORMANCE_PACKAGE, "list", "--client", "--spec-version", mode],
                cwd=work_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if list_proc.returncode != 0:
                raise RuntimeError(f"Listing official {mode} scenarios failed:\n{list_proc.stderr or list_proc.stdout}")
            scenarios = [
                line.strip()[2:].split()[0]
                for line in list_proc.stdout.splitlines()
                if line.strip().startswith("- ")
            ]
            if scenario_filter:
                scenarios = [s for s in scenarios if s == scenario_filter]
            for scenario in scenarios:
                scen_dir = work_path / mode / scenario.replace("/", "-")
                scen_dir.mkdir(parents=True, exist_ok=True)
                run_proc = subprocess.run(
                    [
                        "npx",
                        "--yes",
                        CONFORMANCE_PACKAGE,
                        "client",
                        "--command",
                        str(launcher),
                        "--scenario",
                        scenario,
                        "--spec-version",
                        mode,
                        "--timeout",
                        "30000",
                        "--output-dir",
                        str(scen_dir),
                    ],
                    cwd=work_dir,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=90,
                )
                if verbose and run_proc.stderr:
                    sys.stderr.write(run_proc.stderr)
                res = ScenarioResult(mode=mode, scenario=scenario)
                checks_files = list(scen_dir.rglob("checks.json"))
                if not checks_files:
                    res.record("runner", False, f"No checks.json (exit {run_proc.returncode})")
                else:
                    raw_checks = json.loads(checks_files[0].read_text(encoding="utf-8"))
                    for chk in raw_checks:
                        st = str(chk.get("status", "FAILURE")).upper()
                        if st in ("INFO", "SKIPPED"):
                            continue
                        cid = str(chk.get("id") or chk.get("name") or "unnamed")
                        msg = str(chk.get("errorMessage") or chk.get("description") or "")
                        res.record(cid, st == "SUCCESS", msg)
                res.record("bloodypi-client", run_proc.returncode == 0, run_proc.stderr.strip()[-500:])
                results.append(res)
    return results


def to_baseline(results: list[ScenarioResult], official: bool) -> dict[str, Any]:
    tag = CONFORMANCE_PACKAGE if official else f"{CONFORMANCE_PACKAGE} (offline-harness)"
    modes_map: dict[str, dict[str, dict[str, list[str]]]] = {}
    for res in results:
        ids = sorted(res.checks.keys())
        modes_map.setdefault(res.mode, {})[res.scenario] = {
            "passing": [cid for cid in ids if res.checks[cid] == "pass"],
            "failing": [cid for cid in ids if res.checks[cid] == "fail"],
        }
    return {"conformance": tag, "modes": modes_map}


def evaluate_against_baseline(
    results: list[ScenarioResult],
    baseline: dict[str, Any],
    filtered: bool,
) -> tuple[bool, list[str], list[str]]:
    regressions: list[str] = []
    fixed: list[str] = []
    modes_map = baseline.get("modes", {})

    for res in results:
        expected = modes_map.get(res.mode, {}).get(res.scenario)
        label = f"{res.mode} {res.scenario}"
        if expected is None:
            regressions.append(f"{label}: scenario missing from baseline (run --update-baseline)")
            continue
        exp_passing = set(expected.get("passing", []))
        exp_failing = set(expected.get("failing", []))
        for cid, status in sorted(res.checks.items()):
            msg = res.messages.get(cid, "")
            if status == "fail" and cid not in exp_failing:
                regressions.append(f"{label}: {cid} fails{': ' + msg if msg else ''}")
            if status == "pass" and cid in exp_failing:
                fixed.append(f"{label}: {cid}")
        for cid in sorted(exp_passing):
            if cid not in res.checks:
                regressions.append(f"{label}: {cid} was not reported")

    if not filtered:
        ran = {(r.mode, r.scenario) for r in results}
        for mode, scenarios in modes_map.items():
            for scenario in scenarios:
                if (mode, scenario) not in ran:
                    regressions.append(f"{mode} {scenario}: baselined scenario did not run")

    return len(regressions) == 0, regressions, fixed


def print_summary(results: list[ScenarioResult], verbose: bool) -> None:
    for mode in MODES:
        mode_results = [r for r in results if r.mode == mode]
        if not mode_results:
            continue
        print(f"\n{mode}")
        for res in mode_results:
            passing = sum(1 for v in res.checks.values() if v == "pass")
            failing = [k for k, v in sorted(res.checks.items()) if v == "fail"]
            status = "PASS" if not failing else f"FAIL ({len(failing)} known/failing)"
            print(f"  {res.scenario}: {passing}/{len(res.checks)} passed [{status}]")
            if verbose or failing:
                for cid in failing:
                    msg = res.messages.get(cid, "")
                    print(f"    - {cid}{': ' + msg if msg else ''}")


def main() -> int:
    default_bin = os.environ.get("BLOODYPI_BIN") or "./bloodypi"
    default_baseline = pathlib.Path(__file__).resolve().with_name("mcp-conformance-baseline.json")

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bin", dest="bin_path", default=default_bin, help="Path to bloodypi binary")
    ap.add_argument("--baseline", default=str(default_baseline), help="Path to baseline JSON")
    ap.add_argument("--update-baseline", action="store_true", help="Write current results to baseline JSON")
    ap.add_argument("--verbose", action="store_true", help="Print detailed check output and subprocess stderr")
    ap.add_argument("--official", action="store_true", help="Run official @modelcontextprotocol/conformance via npx")
    ap.add_argument("--mode", choices=MODES, default=None, help="Run only one protocol revision")
    ap.add_argument("--scenario", default=None, help="Run only one scenario name")
    # Internal helper flags for embedded stdio MCP server
    ap.add_argument("--stdio-server", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--spec-version", default="2025-03-26", help=argparse.SUPPRESS)
    ap.add_argument("--trace-file", default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.stdio_server:
        return run_stdio_server(args.spec_version, args.trace_file)

    bin_path = pathlib.Path(args.bin_path)
    if not bin_path.is_absolute():
        bin_path = (pathlib.Path.cwd() / bin_path).resolve()
    if not (bin_path.is_file() and os.access(bin_path, os.X_OK)):
        print(f"error: bloodypi binary not executable: {bin_path}", file=sys.stderr)
        return 1

    modes = [args.mode] if args.mode else list(MODES)
    if args.official:
        results = run_official_conformance(bin_path, modes, args.scenario, args.verbose)
    else:
        results = []
        for mode in modes:
            results.extend(run_offline_scenarios_for_mode(mode, bin_path, args.scenario, args.verbose))

    print_summary(results, args.verbose)
    baseline_path = pathlib.Path(args.baseline)

    if args.update_baseline:
        data = to_baseline(results, official=args.official)
        baseline_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"\nUpdated baseline: {baseline_path}")
        return 0

    if not baseline_path.is_file():
        print(f"\nerror: missing baseline file {baseline_path} (run with --update-baseline)", file=sys.stderr)
        return 1

    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    ok, regressions, fixed = evaluate_against_baseline(
        results, baseline, filtered=bool(args.mode or args.scenario)
    )
    if fixed:
        print("\nFixed since the baseline (run with --update-baseline):")
        for line in fixed:
            print(f"  {line}")
    if not ok:
        print("\nRegressions:", file=sys.stderr)
        for line in regressions:
            print(f"  {line}", file=sys.stderr)
        return 1

    total_checks = sum(len(r.checks) for r in results)
    total_pass = sum(sum(1 for v in r.checks.values() if v == "pass") for r in results)
    print(f"\nok: MCP conformance verified ({len(results)} scenarios across {len(modes)} revisions, {total_pass}/{total_checks} checks passing, 0 regressions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
