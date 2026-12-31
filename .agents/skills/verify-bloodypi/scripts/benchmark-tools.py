#!/usr/bin/env python3
"""Measure isolated loopback tool scenarios, including agent startup overhead (Linux)."""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import time

# The existing verifier owns the loopback protocol and synthetic credentials.
_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
spec = importlib.util.spec_from_file_location("verify_tools_e2e", Path(__file__).with_name("verify-tools-e2e.py"))
assert spec and spec.loader
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)

CASES = {
    "read": ({"path": "fixture.txt"}, "needle"),
    "write": ({"path": "created.txt", "content": "created"}, "created.txt"),
    "edit": ({"path": "fixture.txt", "oldText": "needle", "newText": "changed"}, "fixture.txt"),
    "grep": ({"pattern": "needle", "path": "."}, "needle"),
    "find": ({"pattern": "*.txt"}, "fixture.txt"),
    "ls": ({"path": "."}, "fixture.txt"),
    "bash": ({"command": "printf benchmark_bash"}, "benchmark_bash"),
    "bloodmode": ({"script": 'return "benchmark_bloodmode"'}, "benchmark_bloodmode"),
    "jobs": ({"action": "list"}, None),
    "map": ({"mode": "sketch"}, "sample.blood"),
    "review": ({"target": "staged"}, "Delta SLOC"),
}


def _kill_process_group(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _validate_tool_output(name: str, output: str, expected: str | None) -> list[str]:
    errors: list[str] = []
    try:
        verify._assert_no_tool_error(output, name)
    except AssertionError as exc:
        errors.append(str(exc))
    if name == "jobs":
        try:
            payload = json.loads(output)
        except json.JSONDecodeError as exc:
            errors.append(f"jobs output is not valid JSON ({exc}): {output!r}")
        else:
            if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
                errors.append(f"jobs output missing 'jobs' list: {output!r}")
    elif name == "review":
        if "Review · staged" not in output or "Delta SLOC" not in output:
            errors.append(f"review output missing expected staged summary: {output!r}")
    elif expected is not None and expected not in output:
        errors.append(f"tool output missing {expected!r}: {output!r}")
    return errors


def measured_process(command: list[str], cwd: str, env: dict[str, str], timeout: float) -> dict:
    """wait4 reports this process and children it reaped, not detached descendants."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        start = time.monotonic()
        # A separate process permits wait4 accounting without changing the live agent.
        actions = [
            (os.POSIX_SPAWN_OPEN, 0, os.devnull, os.O_RDONLY, 0),
            (os.POSIX_SPAWN_DUP2, out.fileno(), 1),
            (os.POSIX_SPAWN_DUP2, err.fileno(), 2),
        ]
        launcher = ["/bin/sh", "-c", 'cd "$1" || exit 1; shift; exec "$@"', "benchmark", cwd, *command]
        pid = os.posix_spawn(launcher[0], launcher, env, file_actions=actions, setsid=True)
        pidfd: int | None = None
        reaped = False
        try:
            pidfd = os.pidfd_open(pid)
            poller = select.poll()
            poller.register(pidfd, select.POLLIN)
            sampled_peak = None
            deadline = start + timeout
            while True:
                try:
                    if os.path.samefile(f"/proc/{pid}/exe", command[0]):
                        status_text = Path(f"/proc/{pid}/status").read_text()
                        for line in status_text.splitlines():
                            if line.startswith("VmHWM:"):
                                value = int(line.split()[1])
                                sampled_peak = max(sampled_peak or 0, value)
                                break
                except OSError:
                    pass
                remaining = deadline - time.monotonic()
                timeout_ms = max(0.0, min(1.0, remaining * 1000.0))
                ready = poller.poll(timeout_ms)
                if ready or remaining <= 0:
                    timed_out = not ready
                    break
            if timed_out:
                _kill_process_group(pid)
            _, status, usage = os.wait4(pid, 0)
            reaped = True
            returncode = os.waitstatus_to_exitcode(status)
        finally:
            if pidfd is not None:
                os.close(pidfd)
            if not reaped:
                _kill_process_group(pid)
                try:
                    os.waitpid(pid, 0)
                except ChildProcessError:
                    pass
        elapsed = time.monotonic() - start
        out.seek(0)
        err.seek(0)
        return {
            "exit_code": returncode,
            "timed_out": timed_out,
            "elapsed_ms": round(elapsed * 1000, 3),
            "user_cpu_ms": round(usage.ru_utime * 1000, 3),
            "system_cpu_ms": round(usage.ru_stime * 1000, 3),
            "sampled_agent_peak_rss_kib": sampled_peak,
            "wait4_peak_rss_kib": usage.ru_maxrss,
            "stdout": out.read().decode("utf-8", errors="replace"),
            "stderr": err.read().decode("utf-8", errors="replace"),
        }


def run_case(binary: str, name: str, timeout: float) -> dict:
    args, expected = CASES[name]
    turns = [verify._sse_tool_call("bench", name, args), verify._sse_text("BENCHMARK_DONE")]
    with tempfile.TemporaryDirectory(prefix="bloodypi-bench-agent-") as agent, tempfile.TemporaryDirectory(prefix="bloodypi-bench-ws-") as ws, verify._MockResponsesServer(turns) as server:
        verify._write_agent_config(agent, server.port)
        Path(ws, "fixture.txt").write_text("needle\n", encoding="utf-8")
        Path(ws, "sample.blood").write_text("namespace sample\npub fn example() -> i64 { 1 }\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=ws, check=True, capture_output=True)
        subprocess.run(["git", "add", "sample.blood"], cwd=ws, check=True, capture_output=True)
        env = verify._clean_base_env()
        env["BLOODYPI_AGENT_DIR"] = agent
        command = [binary, "--offline", "-p", "--no-session", "--provider", "mock-openai", "--model", "mock-responses-1", "Exercise one tool"]
        result = measured_process(command, ws, env, timeout)
        stdout, stderr = result.pop("stdout"), result.pop("stderr")
        outputs = verify._extract_tool_outputs(server.requests[-1]) if len(server.requests) == 2 else {}
        output = outputs.get("bench")
        errors = []
        if result["timed_out"]:
            errors.append(f"process timed out after {timeout}s (exit_code={result['exit_code']}): {stderr.strip()}")
        elif result["exit_code"] != 0:
            errors.append(f"process exited with code {result['exit_code']}: {stderr.strip()}")
        if "BENCHMARK_DONE" not in stdout:
            errors.append("missing final response")
        if output is None:
            errors.append("missing tool output")
        else:
            errors.extend(_validate_tool_output(name, output, expected))
        if name == "write" and not (Path(ws, "created.txt").is_file() and Path(ws, "created.txt").read_text() == "created"):
            errors.append("write did not create expected file")
        if name == "edit" and Path(ws, "fixture.txt").read_text() != "changed\n":
            errors.append("edit did not change expected file")
        return {"tool": name, "ok": not errors, "errors": errors, **result}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", default="./bloodypi")
    parser.add_argument("--tool", action="append", choices=CASES, help="Select tools; repeat to select multiple")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--json", action="store_true")
    opts = parser.parse_args()
    if not sys.platform.startswith("linux") or not hasattr(os, "pidfd_open"):
        parser.error("Linux with pidfd_open is required")
    if not math.isfinite(opts.timeout) or opts.timeout <= 0:
        parser.error("--timeout must be a finite positive number")
    binary = os.path.abspath(opts.bin)
    if not os.path.isfile(binary) or not os.access(binary, os.X_OK):
        parser.error(f"binary not found or not executable: {binary}")
    results = []
    for name in opts.tool or CASES:
        try:
            results.append(run_case(binary, name, opts.timeout))
        except Exception as exc:
            results.append({"tool": name, "ok": False, "errors": [str(exc)]})
    scope = "Fresh agent process per tool; includes launcher, startup and loopback. CPU includes children reaped by the agent. Sampled agent RSS is /proc VmHWM, may miss final peaks, and excludes children. wait4 RSS may include inherited pre-exec memory and is not aggregate tree memory. Detached jobs and mock server excluded."
    if opts.json:
        print(json.dumps({"ok": all(r["ok"] for r in results), "scope": scope, "results": results}, indent=2))
    else:
        print(scope)
        for r in results:
            if "elapsed_ms" in r:
                rss = r['sampled_agent_peak_rss_kib']
                print(f"{'PASS' if r['ok'] else 'FAIL'} {r['tool']:<10} {r['elapsed_ms']:>9.3f} ms  CPU {r['user_cpu_ms'] + r['system_cpu_ms']:>9.3f} ms  sampled agent peak RSS {str(rss) if rss is not None else 'unavailable'} KiB")
            else:
                print(f"FAIL {r['tool']:<10} error before process completion")
            for error in r["errors"]:
                print(f"  {r['tool']}: {error}", file=sys.stderr)
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
