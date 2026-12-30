#!/usr/bin/env python3
"""Conformance E2E verification for `./bloodypi jobs` detached supervision and NDJSON `serve` (stdlib only)."""

from __future__ import annotations

import argparse
import json
import os
import selectors
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable

from _verify_env import clean_base_env as _clean_env


def _run_jobs(
    bin_path: str,
    args: list[str],
    *,
    timeout: float = 15.0,
) -> tuple[subprocess.CompletedProcess[str], float]:
    t0 = time.monotonic()
    proc = subprocess.run(
        [bin_path, "jobs", *args],
        env=_clean_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )
    return proc, time.monotonic() - t0


def _parse_json(proc: subprocess.CompletedProcess[str], label: str) -> dict[str, Any]:
    if proc.returncode != 0:
        raise AssertionError(
            f"{label} exited with {proc.returncode}: stdout={proc.stdout!r}, stderr={proc.stderr!r}"
        )
    try:
        data = json.loads(proc.stdout)
    except Exception as exc:
        raise AssertionError(f"{label} returned invalid JSON ({exc}): {proc.stdout!r}") from exc
    if not isinstance(data, dict):
        raise AssertionError(f"{label} expected JSON object, got {type(data).__name__}")
    return data


def _cleanup_job(bin_path: str, state_dir: str, job_id: str) -> None:
    try:
        _run_jobs(bin_path, ["stop", "--id", job_id, "--state-dir", state_dir], timeout=5.0)
    except Exception:
        pass
    try:
        _run_jobs(bin_path, ["close", "--id", job_id, "--state-dir", state_dir], timeout=5.0)
    except Exception:
        pass


def check_detached_async_start(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="bloodypi-jobs-async-", ignore_cleanup_errors=True) as state_dir:
        try:
            proc, elapsed = _run_jobs(
                bin_path,
                ["start", "--id", "j_async", "--state-dir", state_dir, "--", "sleep 5"],
                timeout=5.0,
            )
            data = _parse_json(proc, "jobs start j_async")
            if elapsed >= 1.0:
                return False, f"detached start took {elapsed:.3f}s (expected < 1.0s)", {"elapsed_s": elapsed}
            if data.get("id") != "j_async":
                return False, f"unexpected id: {data.get('id')!r}", data
            if data.get("state") != "running":
                return False, f"expected state 'running', got {data.get('state')!r}", data
            pid = data.get("pid")
            if not isinstance(pid, int) or pid <= 0:
                return False, f"expected positive integer pid, got {pid!r}", data
            return True, f"detached start returned running pid={pid} in {elapsed * 1000:.1f}ms", {
                "pid": pid,
                "elapsed_ms": round(elapsed * 1000.0, 1),
            }
        finally:
            _cleanup_job(bin_path, state_dir, "j_async")


def check_live_incremental_tail_stop_eof(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    ticker_cmd = (
        "python3 -u -c \"import time; print('tick1', flush=True); "
        "time.sleep(0.3); print('tick2', flush=True); time.sleep(10)\""
    )
    with tempfile.TemporaryDirectory(prefix="bloodypi-jobs-tail-", ignore_cleanup_errors=True) as state_dir:
        try:
            start_proc, _ = _run_jobs(
                bin_path,
                ["start", "--id", "j_tick", "--state-dir", state_dir, "--", ticker_cmd],
                timeout=5.0,
            )
            _parse_json(start_proc, "jobs start j_tick")

            # Poll for tick1 at offset 0
            offset = 0
            tick1_rec: dict[str, Any] | None = None
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline:
                p, _ = _run_jobs(
                    bin_path,
                    ["tail", "--id", "j_tick", "--state-dir", state_dir, "--offset", str(offset)],
                    timeout=5.0,
                )
                rec = _parse_json(p, "jobs tail tick1")
                if "tick1" in rec.get("text", ""):
                    tick1_rec = rec
                    break
                time.sleep(0.05)

            if tick1_rec is None:
                return False, "timed out waiting for tick1 in incremental tail", {}
            if tick1_rec.get("eof") is not False:
                return False, f"expected eof=false while running, got {tick1_rec.get('eof')!r}", tick1_rec

            offset = int(tick1_rec["next"])

            # Poll for tick2 starting from updated offset
            tick2_rec: dict[str, Any] | None = None
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline:
                p, _ = _run_jobs(
                    bin_path,
                    ["tail", "--id", "j_tick", "--state-dir", state_dir, "--offset", str(offset)],
                    timeout=5.0,
                )
                rec = _parse_json(p, "jobs tail tick2")
                if "tick2" in rec.get("text", ""):
                    tick2_rec = rec
                    break
                time.sleep(0.05)

            if tick2_rec is None:
                return False, "timed out waiting for tick2 in incremental tail", {}
            if "tick1" in tick2_rec.get("text", ""):
                return False, f"duplicate tick1 bytes in second tail: {tick2_rec!r}", tick2_rec
            if int(tick2_rec.get("offset", -1)) != offset:
                return False, f"expected offset {offset}, got {tick2_rec.get('offset')!r}", tick2_rec

            offset = int(tick2_rec["next"])

            stop_proc, _ = _run_jobs(
                bin_path,
                ["stop", "--id", "j_tick", "--state-dir", state_dir],
                timeout=10.0,
            )
            _parse_json(stop_proc, "jobs stop j_tick")

            wait_proc, _ = _run_jobs(
                bin_path,
                ["wait", "--id", "j_tick", "--state-dir", state_dir, "--timeout-ms", "5000"],
                timeout=10.0,
            )
            _parse_json(wait_proc, "jobs wait j_tick")

            eof_proc, _ = _run_jobs(
                bin_path,
                ["tail", "--id", "j_tick", "--state-dir", state_dir, "--offset", str(offset)],
                timeout=5.0,
            )
            eof_rec = _parse_json(eof_proc, "jobs tail eof")
            if eof_rec.get("eof") is not True:
                return False, f"expected eof=true after stop+wait, got {eof_rec.get('eof')!r}", eof_rec
            if "tick1" in eof_rec.get("text", "") or "tick2" in eof_rec.get("text", ""):
                return False, f"unexpected duplicate bytes after eof: {eof_rec!r}", eof_rec

            return True, "incremental tail (tick1 -> tick2 without duplicates) + stop -> wait -> eof=true verified", {
                "final_offset": eof_rec.get("next"),
            }
        finally:
            _cleanup_job(bin_path, state_dir, "j_tick")


def check_ring_buffer_wraparound(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    ring_cmd = "python3 -c \"import sys; sys.stdout.write('A' * (1600 * 1024) + 'TAIL_MARKER_END\\n')\""
    with tempfile.TemporaryDirectory(prefix="bloodypi-jobs-ring-", ignore_cleanup_errors=True) as state_dir:
        try:
            start_proc, _ = _run_jobs(
                bin_path,
                ["start", "--id", "j_ring", "--state-dir", state_dir, "--", ring_cmd],
                timeout=5.0,
            )
            _parse_json(start_proc, "jobs start j_ring")

            wait_proc, _ = _run_jobs(
                bin_path,
                ["wait", "--id", "j_ring", "--state-dir", state_dir, "--timeout-ms", "15000"],
                timeout=20.0,
            )
            wait_data = _parse_json(wait_proc, "jobs wait j_ring")
            if wait_data.get("state") != "exited":
                return False, f"expected exited state for ring job, got {wait_data.get('state')!r}", wait_data

            offset = 0
            first_omitted = 0
            chunks: list[str] = []
            for idx in range(64):
                p, _ = _run_jobs(
                    bin_path,
                    [
                        "tail",
                        "--id",
                        "j_ring",
                        "--state-dir",
                        state_dir,
                        "--offset",
                        str(offset),
                        "--max-bytes",
                        "65536",
                    ],
                    timeout=5.0,
                )
                rec = _parse_json(p, f"jobs tail ring chunk {idx}")
                if idx == 0:
                    first_omitted = int(rec.get("omittedBytes", 0))
                chunks.append(rec.get("text", ""))
                offset = int(rec["next"])
                if rec.get("eof") is True:
                    break
            else:
                return False, "did not reach eof=true within 64 ring tail reads", {"offset": offset}

            collected = "".join(chunks)
            if first_omitted <= 0:
                return False, f"expected omittedBytes > 0 after >1.5 MiB output, got {first_omitted}", {}
            if len(collected.encode("utf-8")) > 1048576:
                return False, f"retained output exceeded 1 MiB ring: {len(collected)} bytes", {}
            if not collected.endswith("TAIL_MARKER_END\n"):
                return False, f"trailing bytes missing TAIL_MARKER_END: {collected[-64:]!r}", {}

            receipt_path = os.path.join(state_dir, "jobs", "j_ring", "result.json")
            with open(receipt_path, "r", encoding="utf-8") as fh:
                receipt = json.load(fh)
            if receipt.get("truncated", {}).get("stdout") is not True:
                return False, f"expected truncated.stdout=true in result.json, got {receipt.get('truncated')!r}", receipt

            return True, f"ring wraparound verified (omittedBytes={first_omitted}, retained={len(collected)}B)", {
                "omitted_bytes": first_omitted,
                "retained_bytes": len(collected),
            }
        finally:
            _cleanup_job(bin_path, state_dir, "j_ring")


def check_timeout_kill(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="bloodypi-jobs-timeout-", ignore_cleanup_errors=True) as state_dir:
        try:
            t0 = time.monotonic()
            start_proc, _ = _run_jobs(
                bin_path,
                ["start", "--id", "j_to", "--timeout-ms", "400", "--state-dir", state_dir, "--", "sleep 10"],
                timeout=5.0,
            )
            _parse_json(start_proc, "jobs start j_to")

            wait_proc, _ = _run_jobs(
                bin_path,
                ["wait", "--id", "j_to", "--state-dir", state_dir, "--timeout-ms", "5000"],
                timeout=10.0,
            )
            elapsed = time.monotonic() - t0
            wait_data = _parse_json(wait_proc, "jobs wait j_to")
            if elapsed >= 2.5:
                return False, f"timeout kill took {elapsed:.3f}s (expected < 2.5s)", wait_data
            state = wait_data.get("state")
            if state not in ("timed_out", "stopped", "cancelled") and not wait_data.get("timedOut"):
                return False, f"expected timed_out/stopped state, got {wait_data!r}", wait_data
            return True, f"timeout kill completed in {elapsed * 1000:.1f}ms (state={state})", {
                "state": state,
                "elapsed_ms": round(elapsed * 1000.0, 1),
            }
        finally:
            _cleanup_job(bin_path, state_dir, "j_to")


def check_concurrent_list_close_and_path_traversal(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="bloodypi-jobs-conc-", ignore_cleanup_errors=True) as state_dir:
        try:
            p1, _ = _run_jobs(bin_path, ["start", "--id", "j_c1", "--state-dir", state_dir, "--", "sleep 5"], timeout=5.0)
            p2, _ = _run_jobs(bin_path, ["start", "--id", "j_c2", "--state-dir", state_dir, "--", "sleep 5"], timeout=5.0)
            _parse_json(p1, "jobs start j_c1")
            _parse_json(p2, "jobs start j_c2")

            list_proc, _ = _run_jobs(bin_path, ["list", "--state-dir", state_dir], timeout=5.0)
            list_data = _parse_json(list_proc, "jobs list")
            ids = {item.get("id") for item in list_data.get("jobs", []) if isinstance(item, dict)}
            if not {"j_c1", "j_c2"}.issubset(ids):
                return False, f"expected j_c1 and j_c2 in list, got {sorted(ids)}", list_data

            c1, _ = _run_jobs(bin_path, ["close", "--id", "j_c1", "--state-dir", state_dir], timeout=10.0)
            c2, _ = _run_jobs(bin_path, ["close", "--id", "j_c2", "--state-dir", state_dir], timeout=10.0)
            _parse_json(c1, "jobs close j_c1")
            _parse_json(c2, "jobs close j_c2")

            list_after_proc, _ = _run_jobs(bin_path, ["list", "--state-dir", state_dir], timeout=5.0)
            list_after = _parse_json(list_after_proc, "jobs list after close")
            ids_after = {item.get("id") for item in list_after.get("jobs", []) if isinstance(item, dict)}
            if "j_c1" in ids_after or "j_c2" in ids_after:
                return False, f"closed jobs still present in list: {sorted(ids_after)}", list_after

            trav_proc, _ = _run_jobs(
                bin_path,
                ["status", "--id", "../../escape", "--state-dir", state_dir],
                timeout=5.0,
            )
            if trav_proc.returncode == 0:
                return False, f"path traversal id '../../escape' unexpectedly exited 0: {trav_proc.stdout!r}", {}

            return True, "concurrent list, close removal, and path traversal rejection verified", {}
        finally:
            _cleanup_job(bin_path, state_dir, "j_c1")
            _cleanup_job(bin_path, state_dir, "j_c2")


def _read_line_with_timeout(proc: subprocess.Popen[str], timeout_s: float) -> str:
    assert proc.stdout is not None
    sel = selectors.DefaultSelector()
    sel.register(proc.stdout, selectors.EVENT_READ)
    try:
        events = sel.select(timeout=timeout_s)
        if not events:
            raise TimeoutError(f"timed out waiting {timeout_s}s for NDJSON reply from jobs serve")
        line = proc.stdout.readline()
        if not line:
            stderr_out = proc.stderr.read() if proc.stderr else ""
            raise EOFError(f"jobs serve closed stdout unexpectedly; stderr={stderr_out!r}")
        return line
    finally:
        sel.close()


def check_interactive_ndjson_serve(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="bloodypi-jobs-serve-", ignore_cleanup_errors=True) as state_dir:
        proc = subprocess.Popen(
            [bin_path, "jobs", "serve", "--state-dir", state_dir],
            env=_clean_env(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        try:
            assert proc.stdin is not None

            def roundtrip(req: dict[str, Any], timeout_s: float = 10.0) -> dict[str, Any]:
                proc.stdin.write(json.dumps(req) + "\n")
                proc.stdin.flush()
                raw = _read_line_with_timeout(proc, timeout_s)
                reply = json.loads(raw)
                if not isinstance(reply, dict):
                    raise AssertionError(f"expected JSON object reply, got {raw!r}")
                if reply.get("id") != req.get("id"):
                    raise AssertionError(f"mismatched reply id: req={req.get('id')!r}, reply={reply!r}")
                if reply.get("ok") is not True:
                    raise AssertionError(f"op {req.get('op')} failed: {reply!r}")
                if reply.get("op") != req.get("op"):
                    raise AssertionError(f"mismatched op: req={req.get('op')!r}, reply={reply!r}")
                return reply

            r_ping = roundtrip({"id": 1, "op": "ping"})
            if r_ping.get("pong") is not True:
                return False, f"ping missing pong:true: {r_ping!r}", r_ping

            r_start = roundtrip({"id": 2, "op": "start", "jobId": "j_srv", "command": "echo serve_ok && sleep 0.1"})
            if r_start.get("jobId") != "j_srv" or not isinstance(r_start.get("pid"), int) or r_start["pid"] <= 0:
                return False, f"unexpected start reply: {r_start!r}", r_start

            r_status = roundtrip({"id": 3, "op": "status", "jobId": "j_srv"})
            if r_status.get("result", {}).get("id") != "j_srv":
                return False, f"unexpected status reply: {r_status!r}", r_status

            r_wait = roundtrip({"id": 4, "op": "wait", "jobId": "j_srv", "timeoutMs": 5000})
            wait_res = r_wait.get("result", {})
            if wait_res.get("state") != "exited" or wait_res.get("exitCode") != 0:
                return False, f"unexpected wait reply: {r_wait!r}", r_wait

            r_tail = roundtrip({"id": 5, "op": "tail", "jobId": "j_srv", "stream": "stdout", "offset": 0})
            tail_res = r_tail.get("result", {})
            if "serve_ok" not in tail_res.get("text", "") or tail_res.get("eof") is not True:
                return False, f"unexpected tail reply: {r_tail!r}", r_tail

            r_close = roundtrip({"id": 6, "op": "close", "jobId": "j_srv"})
            if r_close.get("closed") is not True or r_close.get("jobId") != "j_srv":
                return False, f"unexpected close reply: {r_close!r}", r_close

            proc.stdin.write(json.dumps({"id": 60, "op": "close", "jobId": "../../escape"}) + "\n")
            proc.stdin.flush()
            trav_reply = json.loads(_read_line_with_timeout(proc, 5.0))
            if trav_reply.get("ok") is not False:
                return False, f"expected ok:false for serve close traversal, got {trav_reply!r}", trav_reply

            r_quit = roundtrip({"id": 7, "op": "quit"})
            if r_quit.get("quitting") is not True:
                return False, f"unexpected quit reply: {r_quit!r}", r_quit

            rc = proc.wait(timeout=5.0)
            if rc != 0:
                stderr_out = proc.stderr.read() if proc.stderr else ""
                return False, f"jobs serve exited with {rc}: {stderr_out!r}", {}

            return True, "NDJSON serve round-trip (ping, start, status, wait, tail, close, quit) verified", {}
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5.0)


def check_grandchild_cleanup_and_id_reuse(bin_path: str) -> tuple[bool, str, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="bloodypi-jobs-gc-", ignore_cleanup_errors=True) as state_dir:
        token = f"BLOODYPI_GC_TOK_{os.getpid()}_{int(time.time() * 1000)}"
        try:
            cmd = f"python3 -c 'import time; time.sleep(30)' {token}; echo after"
            start_proc, _ = _run_jobs(
                bin_path,
                ["start", "--id", "j_gc", "--timeout-ms", "300", "--state-dir", state_dir, "--", cmd],
                timeout=5.0,
            )
            _parse_json(start_proc, "jobs start j_gc")

            wait_proc, _ = _run_jobs(
                bin_path,
                ["wait", "--id", "j_gc", "--state-dir", state_dir, "--timeout-ms", "5000"],
                timeout=10.0,
            )
            wait_data = _parse_json(wait_proc, "jobs wait j_gc")
            if wait_data.get("timedOut") is not True:
                return False, f"expected timedOut=true for j_gc, got {wait_data!r}", wait_data

            time.sleep(0.1)
            ps = subprocess.run(["pgrep", "-f", token], capture_output=True, text=True)
            if ps.returncode == 0 and ps.stdout.strip():
                return False, f"grandchild process leaked after timeout: pids={ps.stdout.strip()}", {}

            close_proc, _ = _run_jobs(
                bin_path,
                ["close", "--id", "j_gc", "--state-dir", state_dir],
                timeout=5.0,
            )
            _parse_json(close_proc, "jobs close j_gc")

            reuse_proc, _ = _run_jobs(
                bin_path,
                ["start", "--id", "j_gc", "--wait", "--state-dir", state_dir, "--", "echo reused_ok"],
                timeout=10.0,
            )
            reuse_data = _parse_json(reuse_proc, "jobs start reuse j_gc")
            if reuse_data.get("state") != "exited" or "reused_ok" not in reuse_data.get("stdout", ""):
                return False, f"expected reused job to exit with reused_ok, got {reuse_data!r}", reuse_data

            return True, "grandchild process-group cleanup and ID reuse after close verified", {}
        finally:
            subprocess.run(["pkill", "-9", "-f", token], capture_output=True)
            _cleanup_job(bin_path, state_dir, "j_gc")


CHECKS: list[tuple[str, Callable[[str], tuple[bool, str, dict[str, Any]]]]] = [
    ("detached_async_start", check_detached_async_start),
    ("live_tail_stop_eof", check_live_incremental_tail_stop_eof),
    ("ring_buffer_wraparound", check_ring_buffer_wraparound),
    ("timeout_kill", check_timeout_kill),
    ("concurrent_list_close_traversal", check_concurrent_list_close_and_path_traversal),
    ("interactive_ndjson_serve", check_interactive_ndjson_serve),
    ("grandchild_cleanup_and_id_reuse", check_grandchild_cleanup_and_id_reuse),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify ./bloodypi jobs conformance and NDJSON serve protocol.")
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
