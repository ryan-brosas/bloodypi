#!/usr/bin/env python3
"""End-to-end tool execution verification for ./bloodypi over loopback OpenAI Responses SSE (stdlib only)."""

from __future__ import annotations

import argparse
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Callable, Optional, Union


def _clean_base_env() -> dict[str, str]:
    env = os.environ.copy()
    for k in list(env.keys()):
        if (
            k.endswith("_API_KEY")
            or k.startswith("PI_")
            or k.startswith("BLOODYPI_")
            or k in ("OPENAI_ORG_ID", "ANTHROPIC_AUTH_TOKEN")
        ):
            env.pop(k, None)
    return env


def _sse_tool_call(call_id: str, name: str, args: dict[str, Any]) -> bytes:
    args_json = json.dumps(args)
    events = [
        (
            "response.output_item.added",
            {"type": "response.output_item.added", "item": {"type": "function_call", "call_id": call_id, "name": name}},
        ),
        (
            "response.function_call_arguments.delta",
            {"type": "response.function_call_arguments.delta", "delta": args_json},
        ),
        (
            "response.output_item.done",
            {"type": "response.output_item.done", "item": {"type": "function_call"}},
        ),
        (
            "response.completed",
            {"type": "response.completed", "response": {"usage": {"input_tokens": 100, "output_tokens": 25, "total_tokens": 125}}},
        ),
    ]
    return _format_sse(events)


def _sse_text(text: str) -> bytes:
    events = [
        (
            "response.output_item.added",
            {"type": "response.output_item.added", "item": {"type": "message"}},
        ),
        (
            "response.output_text.delta",
            {"type": "response.output_text.delta", "delta": text},
        ),
        (
            "response.output_item.done",
            {"type": "response.output_item.done", "item": {"type": "message"}},
        ),
        (
            "response.completed",
            {"type": "response.completed", "response": {"usage": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120}}},
        ),
    ]
    return _format_sse(events)


def _format_sse(events: list[tuple[str, dict[str, Any]]]) -> bytes:
    chunks: list[str] = []
    for ev_name, payload in events:
        chunks.append(f"event: {ev_name}\ndata: {json.dumps(payload)}\n\n")
    return "".join(chunks).encode("utf-8")


def _extract_tool_outputs(req_body: dict[str, Any]) -> dict[str, str]:
    outputs: dict[str, str] = {}
    for item in req_body.get("input", []):
        if isinstance(item, dict) and item.get("type") == "function_call_output":
            call_id = str(item.get("call_id", ""))
            outputs[call_id] = str(item.get("output", ""))
    return outputs


TurnSpec = Union[bytes, Callable[[dict[str, Any]], bytes]]


class _MockResponsesServer:
    def __init__(self, turns: list[TurnSpec]) -> None:
        self.turns = turns
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._turn_idx = 0

        parent = self

        class _Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    parsed = json.loads(raw.decode("utf-8"))
                except Exception:
                    parsed = {"_raw": raw.decode("utf-8", errors="replace")}

                with parent._lock:
                    parent.requests.append(parsed)
                    idx = parent._turn_idx
                    parent._turn_idx += 1

                if idx >= len(parent.turns):
                    body = _sse_text("ERROR: unexpected extra turn")
                else:
                    turn = parent.turns[idx]
                    body = turn(parsed) if callable(turn) else turn

                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                self.wfile.flush()

        self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = self._httpd.server_address[1]
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    def __enter__(self) -> "_MockResponsesServer":
        self._thread.start()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=2.0)


def _write_agent_config(agent_dir: str, port: int) -> None:
    models_cfg = {
        "providers": {
            "mock-openai": {
                "baseUrl": f"http://127.0.0.1:{port}/v1",
                "api": "openai-responses",
                "models": [
                    {
                        "id": "mock-responses-1",
                        "name": "Mock Responses 1",
                        "reasoning": False,
                        "contextWindow": 32768,
                        "maxTokens": 4096,
                    }
                ],
            }
        }
    }
    auth_cfg = {
        "mock-openai": {
            "type": "api_key",
            "key": "sk-mock-synthetic",
        }
    }
    with open(os.path.join(agent_dir, "models.json"), "w", encoding="utf-8") as fh:
        json.dump(models_cfg, fh)
    with open(os.path.join(agent_dir, "auth.json"), "w", encoding="utf-8") as fh:
        json.dump(auth_cfg, fh)
    with open(os.path.join(agent_dir, "settings.json"), "w", encoding="utf-8") as fh:
        fh.write("{}\n")


def _run_bloodypi(
    bin_path: str,
    cwd: str,
    agent_dir: str,
    prompt: str,
    extra_args: Optional[list[str]] = None,
    timeout: float = 30.0,
) -> subprocess.CompletedProcess[str]:
    env = _clean_base_env()
    env["BLOODYPI_AGENT_DIR"] = agent_dir
    cmd = [
        bin_path,
        "--offline",
        "-p",
        "--no-session",
        "--provider",
        "mock-openai",
        "--model",
        "mock-responses-1",
    ]
    if extra_args:
        cmd.extend(extra_args)
    cmd.append(prompt)
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _assert_no_tool_error(output: str, tool_name: str) -> None:
    lower = output.lower()
    for bad in ("tool is disabled", "invalid arguments for tool", "unknown tool:"):
        if bad in lower:
            raise AssertionError(f"{tool_name} returned error output: {output!r}")


def check_full_default_tools(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    turns = [
        _sse_tool_call("fc_write", "write", {"path": "created.txt", "content": "hello\nworld_token\n"}),
        _sse_tool_call("fc_read", "read", {"path": "created.txt"}),
        _sse_tool_call("fc_edit", "edit", {"path": "created.txt", "oldText": "world_token", "newText": "edited_token"}),
        _sse_tool_call(
            "fc_grep",
            "grep",
            {"pattern": "needle", "path": None, "glob": "*.txt", "ignoreCase": True, "context": 1, "limit": 10},
        ),
        _sse_tool_call("fc_find", "find", {"pattern": "*.txt"}),
        _sse_tool_call("fc_ls", "ls", {"path": "sub"}),
        _sse_tool_call("fc_bash", "bash", {"command": "cat created.txt"}),
        _sse_text("ALL_TOOLS_OK"),
    ]
    with (
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-agent-") as agent_dir,
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-git-") as ws,
        _MockResponsesServer(turns) as srv,
    ):
        _write_agent_config(agent_dir, srv.port)
        subprocess.run(["git", "init", "-q"], cwd=ws, check=True)
        os.makedirs(os.path.join(ws, "sub"), exist_ok=True)
        os.makedirs(os.path.join(ws, "ignored_dir"), exist_ok=True)
        with open(os.path.join(ws, ".gitignore"), "w", encoding="utf-8") as fh:
            fh.write("ignored.txt\nignored_dir/\n")
        with open(os.path.join(ws, "ignored.txt"), "w", encoding="utf-8") as fh:
            fh.write("SECRET_NEEDLE should not be matched\n")
        with open(os.path.join(ws, "ignored_dir", "skip.txt"), "w", encoding="utf-8") as fh:
            fh.write("SECRET_NEEDLE in ignored dir\n")
        with open(os.path.join(ws, "alpha.txt"), "w", encoding="utf-8") as fh:
            fh.write("line1\nNeedleAlpha\nline3\n")
        with open(os.path.join(ws, "sub", "beta.txt"), "w", encoding="utf-8") as fh:
            fh.write("top\nNEEDLE_BETA\nbottom\n")
        with open(os.path.join(ws, "sub", "data.json"), "w", encoding="utf-8") as fh:
            fh.write('{"ok": true}\n')

        proc = _run_bloodypi(bin_path, ws, agent_dir, "Exercise all 7 built-in tools")
        if proc.returncode != 0:
            return False, f"exit={proc.returncode}, stderr={proc.stderr.strip()!r}", {"stdout": proc.stdout}
        if "ALL_TOOLS_OK" not in proc.stdout:
            return False, f"missing ALL_TOOLS_OK in stdout: {proc.stdout!r}", {}
        if len(srv.requests) != len(turns):
            return False, f"expected {len(turns)} requests, got {len(srv.requests)}", {}

        final_outputs = _extract_tool_outputs(srv.requests[-1])
        expected_ids = ["fc_write", "fc_read", "fc_edit", "fc_grep", "fc_find", "fc_ls", "fc_bash"]
        for cid in expected_ids:
            if cid not in final_outputs:
                return False, f"missing function_call_output for {cid}", {"seen": list(final_outputs.keys())}
            _assert_no_tool_error(final_outputs[cid], cid)

        if "world_token" not in final_outputs["fc_read"]:
            return False, f"read output missing world_token: {final_outputs['fc_read']!r}", {}
        grep_out = final_outputs["fc_grep"]
        if "NeedleAlpha" not in grep_out or "NEEDLE_BETA" not in grep_out:
            return False, f"grep output missing expected matches: {grep_out!r}", {}
        if "SECRET_NEEDLE" in grep_out or "ignored.txt" in grep_out:
            return False, f"grep leaked gitignored file: {grep_out!r}", {}
        find_out = final_outputs["fc_find"]
        if "alpha.txt" not in find_out or "beta.txt" not in find_out or "created.txt" not in find_out:
            return False, f"find output missing expected files: {find_out!r}", {}
        if "ignored.txt" in find_out:
            return False, f"find leaked gitignored file: {find_out!r}", {}
        ls_out = final_outputs["fc_ls"]
        if "beta.txt" not in ls_out or "data.json" not in ls_out:
            return False, f"ls output missing expected entries: {ls_out!r}", {}
        if "edited_token" not in final_outputs["fc_bash"]:
            return False, f"bash output missing edited_token: {final_outputs['fc_bash']!r}", {}

    return True, "all 7 default tools + gitignore verified", {"turns": len(turns)}


def check_nongit_grep_find(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    turns = [
        _sse_tool_call("fc_grep_ng", "grep", {"pattern": "plain_dir_needle", "glob": "*.txt"}),
        _sse_tool_call("fc_find_ng", "find", {"pattern": "*.txt"}),
        _sse_text("NONGIT_OK"),
    ]
    with (
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-agent-") as agent_dir,
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-nongit-") as ws,
        _MockResponsesServer(turns) as srv,
    ):
        _write_agent_config(agent_dir, srv.port)
        os.makedirs(os.path.join(ws, "nested"), exist_ok=True)
        with open(os.path.join(ws, "notes.txt"), "w", encoding="utf-8") as fh:
            fh.write("plain_dir_needle_1\n")
        with open(os.path.join(ws, "nested", "more.txt"), "w", encoding="utf-8") as fh:
            fh.write("plain_dir_needle_2\n")

        proc = _run_bloodypi(bin_path, ws, agent_dir, "Non-git grep and find")
        if proc.returncode != 0:
            return False, f"exit={proc.returncode}, stderr={proc.stderr.strip()!r}", {}
        if "NONGIT_OK" not in proc.stdout:
            return False, f"missing NONGIT_OK in stdout: {proc.stdout!r}", {}

        outputs = _extract_tool_outputs(srv.requests[-1])
        grep_out = outputs.get("fc_grep_ng", "")
        find_out = outputs.get("fc_find_ng", "")
        if "plain_dir_needle_1" not in grep_out or "plain_dir_needle_2" not in grep_out:
            return False, f"non-git grep missing matches: {grep_out!r}", {}
        if "notes.txt" not in find_out or "more.txt" not in find_out:
            return False, f"non-git find missing files: {find_out!r}", {}

    return True, "non-git grep + find verified", {"turns": len(turns)}


def check_tool_filtering(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    with (
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-agent-") as agent_dir,
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-filter-") as ws,
    ):
        with open(os.path.join(ws, "sample.txt"), "w", encoding="utf-8") as fh:
            fh.write("filter_needle\n")

        # 1) --tools read,grep
        turns_allow = [
            _sse_tool_call("fc_grep_allow", "grep", {"pattern": "filter_needle"}),
            _sse_tool_call("fc_write_blocked", "write", {"path": "blocked.txt", "content": "nope"}),
            _sse_text("ALLOWLIST_OK"),
        ]
        with _MockResponsesServer(turns_allow) as srv:
            _write_agent_config(agent_dir, srv.port)
            proc = _run_bloodypi(bin_path, ws, agent_dir, "Test allowlist", extra_args=["--tools", "read,grep"])
            if proc.returncode != 0 or "ALLOWLIST_OK" not in proc.stdout:
                return False, f"--tools read,grep failed: rc={proc.returncode}, out={proc.stdout!r}, err={proc.stderr!r}", {}
            outputs = _extract_tool_outputs(srv.requests[-1])
            if "filter_needle" not in outputs.get("fc_grep_allow", ""):
                return False, f"--tools read,grep grep failed: {outputs.get('fc_grep_allow')!r}", {}
            if "disabled" not in outputs.get("fc_write_blocked", "").lower():
                return False, f"--tools read,grep did not disable write: {outputs.get('fc_write_blocked')!r}", {}
            if os.path.exists(os.path.join(ws, "blocked.txt")):
                return False, "write created blocked.txt despite --tools read,grep", {}

        # 2) --tools -bash
        turns_exclude = [
            _sse_tool_call("fc_grep_ok", "grep", {"pattern": "filter_needle"}),
            _sse_tool_call("fc_bash_blocked", "bash", {"command": "echo SHOULD_NOT_RUN"}),
            _sse_text("EXCLUDE_OK"),
        ]
        with _MockResponsesServer(turns_exclude) as srv:
            _write_agent_config(agent_dir, srv.port)
            proc = _run_bloodypi(bin_path, ws, agent_dir, "Test exclude", extra_args=["--tools", "-bash"])
            if proc.returncode != 0 or "EXCLUDE_OK" not in proc.stdout:
                return False, f"--tools -bash failed: rc={proc.returncode}, out={proc.stdout!r}, err={proc.stderr!r}", {}
            outputs = _extract_tool_outputs(srv.requests[-1])
            if "filter_needle" not in outputs.get("fc_grep_ok", ""):
                return False, f"--tools -bash grep failed: {outputs.get('fc_grep_ok')!r}", {}
            bash_out = outputs.get("fc_bash_blocked", "")
            if "disabled" not in bash_out.lower() or "SHOULD_NOT_RUN" in bash_out:
                return False, f"--tools -bash did not disable bash: {bash_out!r}", {}

    return True, "--tools read,grep and --tools -bash verified", {}


def check_bloodmode(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    lua_script = "\n".join(
        [
            'local w = call_tool("write", [[{"path":"bm_test.txt","content":"bloodmode_e2e_ok\\n"}]])',
            'local r = call_tool("read", [[{"path":"bm_test.txt"}]])',
            'local mp = mesh_put("bm_key", [[{"v":42}]])',
            'local mg = mesh_get("bm_key")',
            'local dr = decision_raise("dec_bm_e2e_01", "Approve deploy?", "coordinator")',
            'local dg = decision_get("dec_bm_e2e_01")',
            'print("READ=" .. tostring(r))',
            'print("MESH_PUT=" .. tostring(mp))',
            'print("MESH_GET=" .. tostring(mg))',
            'print("DEC_RAISE=" .. tostring(dr))',
            'print("DEC_GET=" .. tostring(dg))',
            'return "BLOODMODE_SCRIPT_DONE"',
        ]
    )
    turns = [
        _sse_tool_call("fc_bm_main", "bloodmode", {"script": lua_script}),
        _sse_tool_call("fc_bm_recurse", "bloodmode", {"script": 'return call_tool("bloodmode", "{}")'}),
        _sse_text("BLOODMODE_OK"),
    ]
    with (
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-agent-") as agent_dir,
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-bm-") as ws,
        _MockResponsesServer(turns) as srv,
    ):
        _write_agent_config(agent_dir, srv.port)
        proc = _run_bloodypi(bin_path, ws, agent_dir, "Exercise bloodmode Lua sandbox")
        if proc.returncode != 0:
            return False, f"exit={proc.returncode}, stderr={proc.stderr.strip()!r}", {"stdout": proc.stdout}
        if "BLOODMODE_OK" not in proc.stdout:
            return False, f"missing BLOODMODE_OK in stdout: {proc.stdout!r}", {}
        if len(srv.requests) != len(turns):
            return False, f"expected {len(turns)} requests, got {len(srv.requests)}", {}

        outputs = _extract_tool_outputs(srv.requests[-1])
        main_out = outputs.get("fc_bm_main", "")
        if not main_out:
            return False, "missing function_call_output for fc_bm_main", {"seen": list(outputs.keys())}
        _assert_no_tool_error(main_out, "fc_bm_main")
        for expected in ("bloodmode_e2e_ok", "bm_key", "dec_bm_e2e_01", "Approve deploy?", "BLOODMODE_SCRIPT_DONE"):
            if expected not in main_out:
                return False, f"bloodmode output missing {expected!r}: {main_out!r}", {}

        recurse_out = outputs.get("fc_bm_recurse", "")
        if "self-recursion" not in recurse_out.lower():
            return False, f"bloodmode self-recursion was not blocked: {recurse_out!r}", {}

        written_path = os.path.join(ws, "bm_test.txt")
        if not os.path.isfile(written_path):
            return False, "bloodmode write did not create bm_test.txt", {}
        with open(written_path, "r", encoding="utf-8") as fh:
            if "bloodmode_e2e_ok" not in fh.read():
                return False, "bm_test.txt missing expected content", {}

        mesh_path = os.path.join(ws, ".bloodypi", "runtime", "mesh.json")
        if not os.path.isfile(mesh_path):
            return False, "bloodmode did not persist .bloodypi/runtime/mesh.json", {}
        with open(mesh_path, "r", encoding="utf-8") as fh:
            mesh_raw = fh.read()
        json.loads(mesh_raw)
        if "bm_key" not in mesh_raw or "dec_bm_e2e_01" not in mesh_raw:
            return False, f"mesh.json missing expected keys: {mesh_raw!r}", {}

    return True, "bloodmode Lua write/read, mesh CAS, decision, and self-recursion block verified", {"turns": len(turns)}


def _extract_job_id(output: str) -> str:
    stripped = output.strip()
    if stripped.startswith("{"):
        try:
            data = json.loads(stripped)
            if isinstance(data, dict):
                for key in ("id", "jobId", "job_id"):
                    val = data.get(key)
                    if isinstance(val, str) and val:
                        return val
                job_obj = data.get("job")
                if isinstance(job_obj, dict):
                    val = job_obj.get("id")
                    if isinstance(val, str) and val:
                        return val
        except Exception:
            pass
    for pat in (
        r'"(?:id|jobId|job_id)"\s*:\s*"([^"]+)"',
        r'\bid[=:]\s*([A-Za-z0-9._-]+)',
    ):
        m = re.search(pat, output)
        if m:
            return m.group(1)
    raise AssertionError(f"could not extract job id from start output: {output!r}")


def check_jobs(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    state: dict[str, str] = {"job_id": ""}

    def turn_wait(req: dict[str, Any]) -> bytes:
        outputs = _extract_tool_outputs(req)
        start_out = outputs.get("fc_jobs_start", "")
        _assert_no_tool_error(start_out, "fc_jobs_start")
        job_id = _extract_job_id(start_out)
        state["job_id"] = job_id
        return _sse_tool_call("fc_jobs_wait", "jobs", {"action": "wait", "id": job_id, "timeout_ms": 5000})

    def turn_tail(req: dict[str, Any]) -> bytes:
        return _sse_tool_call("fc_jobs_tail", "jobs", {"action": "tail", "id": state["job_id"]})

    def turn_close(req: dict[str, Any]) -> bytes:
        return _sse_tool_call("fc_jobs_close", "jobs", {"action": "close", "id": state["job_id"]})

    turns: list[TurnSpec] = [
        _sse_tool_call("fc_jobs_start", "jobs", {"action": "start", "command": "echo jobs_e2e_ok"}),
        turn_wait,
        turn_tail,
        _sse_tool_call("fc_jobs_list", "jobs", {"action": "list"}),
        turn_close,
        _sse_tool_call(
            "fc_jobs_bm",
            "bloodmode",
            {
                "script": "\n".join(
                    [
                        'local res = call_tool("jobs", [[{"action":"list"}]])',
                        'print("BM_JOBS=" .. tostring(res))',
                        'return "BM_JOBS_OK"',
                    ]
                )
            },
        ),
        _sse_text("JOBS_E2E_OK"),
    ]
    with (
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-agent-") as agent_dir,
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-jobs-") as ws,
        _MockResponsesServer(turns) as srv,
    ):
        _write_agent_config(agent_dir, srv.port)
        proc = _run_bloodypi(bin_path, ws, agent_dir, "Exercise jobs tool and bloodmode bridge")
        if proc.returncode != 0:
            return False, f"exit={proc.returncode}, stderr={proc.stderr.strip()!r}", {"stdout": proc.stdout}
        if "JOBS_E2E_OK" not in proc.stdout:
            return False, f"missing JOBS_E2E_OK in stdout: {proc.stdout!r}", {}
        if len(srv.requests) != len(turns):
            return False, f"expected {len(turns)} requests, got {len(srv.requests)}", {}

        outputs = _extract_tool_outputs(srv.requests[-1])
        expected_ids = ["fc_jobs_start", "fc_jobs_wait", "fc_jobs_tail", "fc_jobs_list", "fc_jobs_close", "fc_jobs_bm"]
        for cid in expected_ids:
            if cid not in outputs:
                return False, f"missing function_call_output for {cid}", {"seen": list(outputs.keys())}
            _assert_no_tool_error(outputs[cid], cid)

        job_id = state["job_id"]
        if not job_id:
            return False, "job_id was empty after start", {}
        if "jobs_e2e_ok" not in outputs["fc_jobs_tail"]:
            return False, f"jobs tail output missing jobs_e2e_ok: {outputs['fc_jobs_tail']!r}", {}
        if job_id not in outputs["fc_jobs_list"]:
            return False, f"jobs list output missing job id {job_id!r}: {outputs['fc_jobs_list']!r}", {}
        if "BM_JOBS_OK" not in outputs["fc_jobs_bm"]:
            return False, f"bloodmode calling jobs failed: {outputs['fc_jobs_bm']!r}", {}

    return True, "jobs start/wait/tail/list/close and bloodmode->jobs verified", {"turns": len(turns), "job_id": state["job_id"]}


def check_map(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    turns: list[TurnSpec] = [
        _sse_tool_call("fc_map_sketch", "map", {"mode": "sketch"}),
        _sse_tool_call("fc_map_focus", "map", {"mode": "focus", "query": "compute"}),
        _sse_tool_call("fc_map_impact", "map", {"mode": "impact", "targets": ["src/lib.blood"]}),
        _sse_text("MAP_E2E_OK"),
    ]
    with (
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-agent-") as agent_dir,
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-map-") as ws,
        _MockResponsesServer(turns) as srv,
    ):
        _write_agent_config(agent_dir, srv.port)
        os.makedirs(os.path.join(ws, "src"), exist_ok=True)
        with open(os.path.join(ws, "workspace.blood"), "w", encoding="utf-8") as fh:
            fh.write('Workspace {\n    name: "map-e2e",\n    members: ["src"],\n}\n')
        with open(os.path.join(ws, "src", "lib.blood"), "w", encoding="utf-8") as fh:
            fh.write("namespace lib\n\npub fn compute(x: i64) -> i64 {\n    x + 1\n}\n")
        with open(os.path.join(ws, "src", "caller.blood"), "w", encoding="utf-8") as fh:
            fh.write("namespace caller\n\npub fn run() -> i64 {\n    lib.compute(41)\n}\n")

        proc = _run_bloodypi(bin_path, ws, agent_dir, "Exercise map tool")
        if proc.returncode != 0:
            return False, f"exit={proc.returncode}, stderr={proc.stderr.strip()!r}", {"stdout": proc.stdout}
        if "MAP_E2E_OK" not in proc.stdout:
            return False, f"missing MAP_E2E_OK in stdout: {proc.stdout!r}", {}
        if len(srv.requests) != len(turns):
            return False, f"expected {len(turns)} requests, got {len(srv.requests)}", {}

        outputs = _extract_tool_outputs(srv.requests[-1])
        expected_ids = ["fc_map_sketch", "fc_map_focus", "fc_map_impact"]
        for cid in expected_ids:
            if cid not in outputs:
                return False, f"missing function_call_output for {cid}", {"seen": list(outputs.keys())}
            _assert_no_tool_error(outputs[cid], cid)

        sketch_out = outputs["fc_map_sketch"]
        if ".blood" not in sketch_out and "compute" not in sketch_out and "run" not in sketch_out:
            return False, f"map sketch output missing .blood symbols/files: {sketch_out!r}", {}
        focus_out = outputs["fc_map_focus"]
        if "compute" not in focus_out:
            return False, f"map focus output missing compute: {focus_out!r}", {}
        impact_out = outputs["fc_map_impact"]
        if "src/caller.blood" not in impact_out:
            return False, f"map impact output missing src/caller.blood: {impact_out!r}", {}

    return True, "map sketch/focus/impact verified", {"turns": len(turns)}


def check_review(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    turns: list[TurnSpec] = [
        _sse_tool_call("fc_review_staged", "review", {"target": "staged"}),
        _sse_tool_call(
            "fc_review_boundary",
            "review",
            {
                "target": "staged",
                "boundaries": [
                    {
                        "from": "src/a.blood",
                        "to": "src/b.blood",
                        "reason": "a must not import b",
                    }
                ],
            },
        ),
        _sse_text("REVIEW_E2E_OK"),
    ]
    with (
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-agent-") as agent_dir,
        tempfile.TemporaryDirectory(prefix="bloodypi-e2e-review-") as ws,
        _MockResponsesServer(turns) as srv,
    ):
        _write_agent_config(agent_dir, srv.port)
        os.makedirs(os.path.join(ws, "src"), exist_ok=True)
        with open(os.path.join(ws, "workspace.blood"), "w", encoding="utf-8") as fh:
            fh.write('Workspace {\n    name: "review-e2e",\n    members: ["src"],\n}\n')
        with open(os.path.join(ws, "src", "b.blood"), "w", encoding="utf-8") as fh:
            fh.write("namespace b\n\npub fn helper(x: i64) -> i64 {\n    x + 1\n}\n")
        with open(os.path.join(ws, "src", "a.blood"), "w", encoding="utf-8") as fh:
            fh.write("namespace a\n\npub fn entry() -> i64 {\n    1\n}\n")

        def _git(*git_args: str) -> None:
            res = subprocess.run(
                ["git", *git_args],
                cwd=ws,
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode != 0:
                raise RuntimeError(f"git {' '.join(git_args)} failed: {res.stderr.strip()}")

        _git("init")
        _git("config", "user.email", "e2e@bloodypi.local")
        _git("config", "user.name", "E2E")
        _git("add", "workspace.blood", "src/b.blood", "src/a.blood")
        _git("commit", "-m", "init")

        with open(os.path.join(ws, "src", "a.blood"), "w", encoding="utf-8") as fh:
            fh.write(
                "namespace a\n\nimport b\n\npub fn entry(x: i64) -> i64 {\n"
                "    if x > 0 {\n        b.helper(x)\n    } else {\n        0\n    }\n}\n"
            )
        _git("add", "src/a.blood")

        proc = _run_bloodypi(bin_path, ws, agent_dir, "Exercise review tool")
        if proc.returncode != 0:
            return False, f"exit={proc.returncode}, stderr={proc.stderr.strip()!r}", {"stdout": proc.stdout}
        if "REVIEW_E2E_OK" not in proc.stdout:
            return False, f"missing REVIEW_E2E_OK in stdout: {proc.stdout!r}", {}
        if len(srv.requests) != len(turns):
            return False, f"expected {len(turns)} requests, got {len(srv.requests)}", {}

        outputs = _extract_tool_outputs(srv.requests[-1])
        expected_ids = ["fc_review_staged", "fc_review_boundary"]
        for cid in expected_ids:
            if cid not in outputs:
                return False, f"missing function_call_output for {cid}", {"seen": list(outputs.keys())}
            _assert_no_tool_error(outputs[cid], cid)

        staged_out = outputs["fc_review_staged"]
        if "Review" not in staged_out or "Delta SLOC" not in staged_out:
            return False, f"review staged output missing report metrics: {staged_out!r}", {}

        boundary_out = outputs["fc_review_boundary"]
        if "explicit policy" not in boundary_out and "policy violations" not in boundary_out:
            return False, f"review boundary output missing policy finding: {boundary_out!r}", {}

        env = _clean_base_env()
        env["BLOODYPI_AGENT_DIR"] = agent_dir
        cli_proc = subprocess.run(
            [bin_path, "review", "--staged", "--json"],
            cwd=ws,
            env=env,
            capture_output=True,
            text=True,
            timeout=30.0,
        )
        if cli_proc.returncode != 0:
            return False, f"cli review exit={cli_proc.returncode}, stderr={cli_proc.stderr.strip()!r}", {"stdout": cli_proc.stdout}
        try:
            report_json = json.loads(cli_proc.stdout)
        except Exception as exc:
            return False, f"cli review --json invalid JSON: {exc}", {"stdout": cli_proc.stdout}
        if report_json.get("schemaVersion") != 1:
            return False, f"unexpected schemaVersion: {report_json.get('schemaVersion')!r}", {}
        if "blockingFindings" not in report_json:
            return False, "missing blockingFindings in CLI JSON output", {}
        if report_json.get("target") != "staged":
            return False, f"unexpected target: {report_json.get('target')!r}", {}
        if "src/a.blood" not in report_json.get("changed", []):
            return False, f"src/a.blood missing from changed: {report_json.get('changed')!r}", {}

        cli_block_proc = subprocess.run(
            [
                bin_path,
                "review",
                "--staged",
                "--boundary",
                "src/a.blood:src/b.blood:blocked",
                "--json",
            ],
            cwd=ws,
            env=env,
            capture_output=True,
            text=True,
            timeout=30.0,
        )
        if cli_block_proc.returncode != 2:
            return (
                False,
                f"cli review --boundary expected exit=2, got {cli_block_proc.returncode}, stderr={cli_block_proc.stderr.strip()!r}",
                {"stdout": cli_block_proc.stdout},
            )
        try:
            block_json = json.loads(cli_block_proc.stdout)
        except Exception as exc:
            return False, f"cli review --boundary --json invalid JSON: {exc}", {"stdout": cli_block_proc.stdout}
        if block_json.get("blockingFindings", 0) < 1:
            return False, f"expected blockingFindings >= 1, got {block_json.get('blockingFindings')!r}", {}

    return True, "review tool (staged + boundary) and CLI --staged --json (exit 0 + exit 2) verified", {"turns": len(turns)}


CHECKS: list[tuple[str, Callable[[str], tuple[bool, str, dict[str, Any]]]]] = [
    ("full_default_tools", check_full_default_tools),
    ("nongit_grep_find", check_nongit_grep_find),
    ("tool_filtering", check_tool_filtering),
    ("bloodmode", check_bloodmode),
    ("jobs", check_jobs),
    ("map", check_map),
    ("review", check_review),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify ./bloodypi tool execution end-to-end via loopback OpenAI Responses SSE.")
    parser.add_argument("--bin", default="./bloodypi", help="Path to bloodypi binary")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.abspath(os.path.join(script_dir, "..", "..", "..", ".."))
    bin_path = args.bin if os.path.isabs(args.bin) else os.path.abspath(os.path.join(repo_root, args.bin))

    if not os.path.isfile(bin_path) or not os.access(bin_path, os.X_OK):
        msg = f"Binary not found or not executable: {bin_path}"
        if args.json:
            print(json.dumps({"ok": False, "error": msg, "results": []}))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    results: list[dict[str, Any]] = []
    all_ok = True
    for name, fn in CHECKS:
        t0 = time.monotonic()
        try:
            ok, message, details = fn(bin_path)
        except Exception as exc:
            ok, message, details = False, f"exception: {exc}", {}
        elapsed_ms = round((time.monotonic() - t0) * 1000.0, 1)
        if not ok:
            all_ok = False
        results.append(
            {
                "name": name,
                "status": "PASS" if ok else "FAIL",
                "elapsed_ms": elapsed_ms,
                "message": message,
                "details": details,
            }
        )

    if args.json:
        print(json.dumps({"ok": all_ok, "results": results}, indent=2))
    else:
        name_w = max(len(r["name"]) for r in results)
        for r in results:
            print(f"{r['status']:<4}  {r['name']:<{name_w}}  {r['elapsed_ms']:>7.1f}ms  {r['message']}")
        passed = sum(1 for r in results if r["status"] == "PASS")
        print(f"\nSummary: {passed}/{len(results)} passed")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
