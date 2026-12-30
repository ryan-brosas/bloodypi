#!/usr/bin/env python3
"""Stress and concurrency verification for pi_bloodmode (Fabric runtime) via ./bloodypi (stdlib only)."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Callable, Union

from _verify_env import clean_base_env as _clean_base_env


def _run_cli(
    bin_path: str,
    args: list[str],
    *,
    cwd: str,
    env: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [bin_path, *args],
        cwd=cwd,
        env=env if env is not None else _clean_base_env(),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _parse_json(raw: str, label: str) -> dict[str, Any]:
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"{label} returned invalid JSON: {exc}; raw={raw[:240]!r}") from exc
    if not isinstance(obj, dict):
        raise AssertionError(f"{label} expected JSON object, got {type(obj).__name__}")
    return obj


def _sse_tool_call(call_id: str, name: str, args: dict[str, Any]) -> bytes:
    events = [
        (
            "response.output_item.added",
            {"type": "response.output_item.added", "item": {"type": "function_call", "call_id": call_id, "name": name}},
        ),
        (
            "response.function_call_arguments.delta",
            {"type": "response.function_call_arguments.delta", "delta": json.dumps(args)},
        ),
        (
            "response.output_item.done",
            {"type": "response.output_item.done", "item": {"type": "function_call"}},
        ),
        (
            "response.completed",
            {"type": "response.completed", "response": {"usage": {"input_tokens": 50, "output_tokens": 15, "total_tokens": 65}}},
        ),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(pl)}\n\n" for ev, pl in events).encode("utf-8")


def _sse_text(text: str) -> bytes:
    events = [
        ("response.output_item.added", {"type": "response.output_item.added", "item": {"type": "message"}}),
        ("response.output_text.delta", {"type": "response.output_text.delta", "delta": text}),
        ("response.output_item.done", {"type": "response.output_item.done", "item": {"type": "message"}}),
        (
            "response.completed",
            {"type": "response.completed", "response": {"usage": {"input_tokens": 50, "output_tokens": 15, "total_tokens": 65}}},
        ),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(pl)}\n\n" for ev, pl in events).encode("utf-8")


def _extract_tool_outputs(req_body: dict[str, Any]) -> dict[str, str]:
    outputs: dict[str, str] = {}
    for item in req_body.get("input", []):
        if isinstance(item, dict) and item.get("type") == "function_call_output":
            outputs[str(item.get("call_id", ""))] = str(item.get("output", ""))
    return outputs


TurnSpec = Union[bytes, Callable[[dict[str, Any]], bytes]]


class _MockResponsesServer:
    def __init__(self, turns: list[TurnSpec]) -> None:
        self.turns = turns
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._idx = 0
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
                    parsed = {}
                with parent._lock:
                    parent.requests.append(parsed)
                    idx = parent._idx
                    parent._idx += 1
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
    with open(os.path.join(agent_dir, "models.json"), "w", encoding="utf-8") as fh:
        json.dump(
            {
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
            },
            fh,
        )
    with open(os.path.join(agent_dir, "auth.json"), "w", encoding="utf-8") as fh:
        json.dump({"mock-openai": {"type": "api_key", "key": "sk-mock-synthetic"}}, fh)
    with open(os.path.join(agent_dir, "settings.json"), "w", encoding="utf-8") as fh:
        fh.write("{}\n")


def check_mesh_cas_contention(bin_path: str, repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="bloodypi-mesh-stress-") as state_dir:
        workers = 8

        def put_distinct(idx: int) -> dict[str, Any]:
            key = f"distinct_{idx}"
            val = json.dumps({"worker": idx, "ok": True})
            proc = _run_cli(
                bin_path,
                ["bloodmode", "mesh", "put", key, val, "--expected-version", "any", "--state-dir", state_dir],
                cwd=repo_root,
            )
            if proc.returncode != 0:
                raise AssertionError(f"distinct put[{idx}] failed (rc={proc.returncode}): {proc.stderr!r}")
            out = _parse_json(proc.stdout, f"distinct put[{idx}]")
            if not out.get("ok"):
                raise AssertionError(f"distinct put[{idx}] not ok: {out}")
            return out

        with ThreadPoolExecutor(max_workers=workers) as pool:
            distinct_results = list(pool.map(put_distinct, range(workers)))

        def put_competing_cas(idx: int) -> int:
            for attempt in range(40):
                get_proc = _run_cli(
                    bin_path,
                    ["bloodmode", "mesh", "get", "shared/hot", "--state-dir", state_dir],
                    cwd=repo_root,
                )
                if get_proc.returncode != 0:
                    raise AssertionError(f"competing get[{idx}] failed: {get_proc.stderr!r}")
                cur_doc = _parse_json(get_proc.stdout, f"competing get[{idx}]")
                expected_ver = int(cur_doc.get("version", 0)) if cur_doc.get("found", True) and "version" in cur_doc else 0
                val = json.dumps({"worker": idx, "attempt": attempt})
                put_proc = _run_cli(
                    bin_path,
                    [
                        "bloodmode",
                        "mesh",
                        "put",
                        "shared/hot",
                        val,
                        "--expected-version",
                        str(expected_ver),
                        "--state-dir",
                        state_dir,
                    ],
                    cwd=repo_root,
                )
                if put_proc.returncode == 0:
                    out = _parse_json(put_proc.stdout, f"competing put[{idx}]")
                    if out.get("ok"):
                        return int(out["version"])
                time.sleep(0.01)
            raise AssertionError(f"competing put[{idx}] exhausted retries")

        with ThreadPoolExecutor(max_workers=workers) as pool:
            cas_versions = list(pool.map(put_competing_cas, range(workers)))

        mesh_file = os.path.join(state_dir, "mesh.json")
        if not os.path.isfile(mesh_file):
            return False, "mesh.json was not created", {}
        with open(mesh_file, "r", encoding="utf-8") as fh:
            mesh_data = json.load(fh)

        entries = mesh_data.get("entries", {})
        missing = [f"distinct_{i}" for i in range(workers) if f"distinct_{i}" not in entries]
        if missing:
            return False, f"lost distinct writes: {missing}", {}
        sorted_versions = sorted(cas_versions)
        if len(sorted_versions) != workers or any(
            sorted_versions[i] >= sorted_versions[i + 1] for i in range(workers - 1)
        ):
            return False, f"non-monotonic CAS versions: {sorted_versions}", {}

        return True, f"8 distinct + 8 competing CAS writes monotonic ({len(distinct_results)}+{len(cas_versions)})", {
            "cas_versions": sorted_versions,
        }


def check_dead_pid_stale_lock_recovery(bin_path: str, repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="bloodypi-stale-lock-") as state_dir:
        lock_dir = os.path.join(state_dir, ".lock")
        os.makedirs(lock_dir, exist_ok=True)
        owner_file = os.path.join(lock_dir, "owner")
        with open(owner_file, "w", encoding="utf-8") as fh:
            fh.write("stale-holder\n999999\n1\n")

        proc = _run_cli(
            bin_path,
            [
                "bloodmode",
                "mesh",
                "put",
                "stale_recover",
                '{"recovered":true}',
                "--expected-version",
                "any",
                "--state-dir",
                state_dir,
            ],
            cwd=repo_root,
        )
        if proc.returncode != 0:
            return False, f"mesh put with stale lock failed (rc={proc.returncode}): {proc.stderr!r}", {}
        out = _parse_json(proc.stdout, "stale lock mesh put")
        if not out.get("ok"):
            return False, f"stale lock mesh put not ok: {out}", {}
        if os.path.exists(lock_dir):
            return False, ".lock directory still exists after reaping", {}

        get_proc = _run_cli(
            bin_path,
            ["bloodmode", "mesh", "get", "stale_recover", "--state-dir", state_dir],
            cwd=repo_root,
        )
        if get_proc.returncode != 0 or "recovered" not in get_proc.stdout:
            return False, f"mesh get after stale lock recovery failed: {get_proc.stdout!r}", {}
        return True, "dead-PID stale lock reaped cleanly", {}


def check_index_db_wal_actors_memory(bin_path: str, repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="bloodypi-wal-stress-") as state_dir:
        def memory_worker(idx: int) -> None:
            key = f"note_{idx}"
            body = f"fabric wal concurrency benchmark token_{idx}"
            p_put = _run_cli(
                bin_path,
                ["bloodmode", "memory", "put", key, body, "--state-dir", state_dir],
                cwd=repo_root,
            )
            if p_put.returncode != 0:
                raise AssertionError(f"memory put[{idx}] failed: {p_put.stderr!r} {p_put.stdout!r}")
            p_search = _run_cli(
                bin_path,
                ["bloodmode", "memory", "search", f"token_{idx}", "--state-dir", state_dir],
                cwd=repo_root,
            )
            if p_search.returncode != 0 or key not in p_search.stdout:
                raise AssertionError(f"memory search[{idx}] failed: rc={p_search.returncode} out={p_search.stdout!r} err={p_search.stderr!r}")

        def actor_worker(idx: int) -> None:
            actor = f"worker_{idx}"
            msg = f"hello_actor_{idx}"
            p_spawn = _run_cli(
                bin_path,
                ["bloodmode", "eval", f"return actor_spawn('{actor}', 16)", "--state-dir", state_dir],
                cwd=repo_root,
            )
            if p_spawn.returncode != 0:
                raise AssertionError(f"actor_spawn[{idx}] failed: {p_spawn.stderr!r} {p_spawn.stdout!r}")
            p_send = _run_cli(
                bin_path,
                ["bloodmode", "actors", "send", actor, msg, "--from", "coord", "--state-dir", state_dir],
                cwd=repo_root,
            )
            if p_send.returncode != 0:
                raise AssertionError(f"actors send[{idx}] failed: {p_send.stderr!r} {p_send.stdout!r}")
            p_steer = _run_cli(
                bin_path,
                ["bloodmode", "actors", "steer", actor, f"steer_msg_{idx}", "--state-dir", state_dir],
                cwd=repo_root,
            )
            if p_steer.returncode != 0:
                raise AssertionError(f"actors steer[{idx}] failed: {p_steer.stderr!r} {p_steer.stdout!r}")
            p_recv = _run_cli(
                bin_path,
                ["bloodmode", "actors", "recv", actor, "--state-dir", state_dir],
                cwd=repo_root,
            )
            if p_recv.returncode != 0 or msg not in p_recv.stdout:
                raise AssertionError(f"actors recv[{idx}] failed: rc={p_recv.returncode} out={p_recv.stdout!r} err={p_recv.stderr!r}")

        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(memory_worker, i) for i in range(4)] + [pool.submit(actor_worker, i) for i in range(4)]
            for fut in futs:
                fut.result()

        db_file = os.path.join(state_dir, "index.sqlite")
        if not os.path.isfile(db_file) or os.path.getsize(db_file) == 0:
            return False, "index.sqlite missing or empty after concurrent memory+actor ops", {}
        return True, "concurrent memory put/search + actor send/steer/recv WAL OK", {}


def check_detached_background_bloodmode(bin_path: str, repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    with (
        tempfile.TemporaryDirectory(prefix="bloodypi-bg-agent-") as agent_dir,
        tempfile.TemporaryDirectory(prefix="bloodypi-bg-state-") as state_dir,
    ):
        def turn_wait(req_body: dict[str, Any]) -> bytes:
            outputs = _extract_tool_outputs(req_body)
            raw = outputs.get("fc_bg_start", "")
            try:
                parsed = json.loads(raw)
                task_id = str(parsed.get("task_id", ""))
            except Exception:
                task_id = ""
            if not task_id:
                return _sse_text(f"ERROR_NO_TASK_ID:{raw}")
            return _sse_tool_call(
                "fc_bg_wait",
                "bloodmode",
                {"action": "task_wait", "task_id": task_id, "state_dir": state_dir, "timeout_ms": 10000},
            )

        turns: list[TurnSpec] = [
            _sse_tool_call(
                "fc_bg_start",
                "bloodmode",
                {
                    "script": "print('BG_BLOODMODE_OK'); return 'bg_done'",
                    "background": True,
                    "state_dir": state_dir,
                },
            ),
            turn_wait,
            _sse_text("DETACHED_BG_OK"),
        ]

        with _MockResponsesServer(turns) as srv:
            _write_agent_config(agent_dir, srv.port)
            env = _clean_base_env()
            env["BLOODYPI_AGENT_DIR"] = agent_dir
            proc = subprocess.run(
                [
                    bin_path,
                    "--offline",
                    "-p",
                    "--no-session",
                    "--provider",
                    "mock-openai",
                    "--model",
                    "mock-responses-1",
                    "run detached bloodmode",
                ],
                cwd=repo_root,
                env=env,
                capture_output=True,
                text=True,
                timeout=30.0,
            )
            if proc.returncode != 0 or "DETACHED_BG_OK" not in proc.stdout:
                return False, f"detached --print failed (rc={proc.returncode}): stdout={proc.stdout!r} stderr={proc.stderr!r}", {}
            if len(srv.requests) < 3:
                return False, f"expected 3 turns, got {len(srv.requests)}", {}

            wait_out = _extract_tool_outputs(srv.requests[2]).get("fc_bg_wait", "")
            if "BG_BLOODMODE_OK" not in wait_out and "exited" not in wait_out and "completed" not in wait_out:
                return False, f"task_wait output did not reflect completed detached run: {wait_out!r}", {}

            wal_candidates = [
                os.path.join(state_dir, "wal"),
                os.path.join(state_dir, "durable"),
            ]
            tasks_candidates = [
                os.path.join(state_dir, "tasks"),
                os.path.join(state_dir, "jobs"),
            ]
            durable_files = [
                os.path.join(root, f)
                for cand in wal_candidates
                if os.path.isdir(cand)
                for root, _, files in os.walk(cand)
                for f in files
                if os.path.getsize(os.path.join(root, f)) > 0
            ]
            if not durable_files:
                return False, f"missing non-empty pi_durable WAL files under {wal_candidates[0]}", {}
            if not any(os.path.isdir(cand) for cand in tasks_candidates):
                return False, f"missing tasks/jobs state dir under {tasks_candidates[0]}", {}

            return True, f"detached background bloodmode + task_wait + durable WAL OK ({len(durable_files)} WAL files)", {
                "durable_files": len(durable_files),
            }


CHECKS: list[tuple[str, Callable[[str, str], tuple[bool, str, dict[str, Any]]]]] = [
    ("mesh_cas_contention", check_mesh_cas_contention),
    ("dead_pid_stale_lock_recovery", check_dead_pid_stale_lock_recovery),
    ("index_db_wal_actors_memory", check_index_db_wal_actors_memory),
    ("detached_background_bloodmode", check_detached_background_bloodmode),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Fabric/bloodmode runtime concurrency and durability.")
    parser.add_argument("--bin", default="./bloodypi", help="Path to bloodypi binary")
    parser.add_argument("--filter", default="", help="Run only checks matching substring")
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

    selected = [(n, fn) for n, fn in CHECKS if not args.filter or args.filter in n]
    if not selected:
        print(f"No checks matched --filter {args.filter!r}", file=sys.stderr)
        return 2

    results: list[dict[str, Any]] = []
    all_ok = True
    for name, fn in selected:
        t0 = time.monotonic()
        try:
            ok, message, details = fn(bin_path, repo_root)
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
