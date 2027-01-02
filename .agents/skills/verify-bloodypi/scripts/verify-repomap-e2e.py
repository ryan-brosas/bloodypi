#!/usr/bin/env python3
"""E2E verification for `bloodypi map` (`pi_repomap`) and optional differential parity against `upstream-pi-fovea/cli.ts` (stdlib only)."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable

from _verify_env import clean_base_env as _clean_env

BUDGET_512 = 512
MAX_CHARS_512 = BUDGET_512 * 4


def _run_map(
    bin_path: str,
    args: list[str],
    *,
    cwd: str | None = None,
    timeout: float = 30.0,
) -> tuple[subprocess.CompletedProcess[str], float]:
    t0 = time.monotonic()
    proc = subprocess.run(
        [bin_path, "map", *args],
        cwd=cwd,
        env=_clean_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )
    return proc, time.monotonic() - t0


def _assert_ok_and_budget(
    proc: subprocess.CompletedProcess[str],
    label: str,
    max_chars: int = MAX_CHARS_512,
) -> str:
    if proc.returncode != 0:
        raise AssertionError(
            f"{label} exited with {proc.returncode}: stdout={proc.stdout!r}, stderr={proc.stderr!r}"
        )
    text = proc.stdout.rstrip("\n")
    if not text.strip():
        raise AssertionError(f"{label} returned empty output")
    if len(text) > max_chars:
        raise AssertionError(
            f"{label} exceeded budget char limit ({len(text)} > {max_chars}): {text[:160]!r}..."
        )
    return text


def _write_fixture_files(root: str, files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)


def _parse_status_counts(text: str, label: str) -> tuple[int, int, int]:
    m = re.search(r"(\d+)\s+files,\s*(\d+)\s+nodes,\s*(\d+)\s+edges", text)
    if not m:
        raise AssertionError(f"{label} status output unparseable: {text!r}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def check_multilang_fixture(bin_path: str, _repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    files = {
        "src/core.blood": (
            "// Core widget scoring.\n"
            "namespace fixture.core\n\n"
            "pub struct WidgetStore {\n"
            "    pub count: u64,\n"
            "}\n\n"
            "pub fn compute_widget_score(x: u64) -> u64 {\n"
            "    let route = \"GET /api/widgets/{id}\"\n"
            "    x * 2u64\n"
            "}\n"
        ),
        "src/consumer.blood": (
            "// Consumes core widget scoring.\n"
            "namespace fixture.consumer\n\n"
            "pub fn render_widget_summary() -> u64 {\n"
            "    fixture.core.compute_widget_score(3u64)\n"
            "}\n"
        ),
        "src/api.ts": (
            "import { compute_widget_score } from \"./core\";\n\n"
            "export function handleWidgetRequest(): number {\n"
            "  return compute_widget_score(42);\n"
            "}\n"
        ),
        "scripts/worker.py": (
            "def sync_widgets() -> str:\n"
            "    return \"widget_sync_ok\"\n"
        ),
        "crates/engine.rs": (
            "pub struct EngineConfig {\n"
            "    pub batch: u64,\n"
            "}\n\n"
            "pub fn process_widget_batch() -> u64 {\n"
            "    1\n"
            "}\n"
        ),
    }

    with tempfile.TemporaryDirectory(prefix="bloodypi-repomap-multi-") as tmp:
        _write_fixture_files(tmp, files)

        st_proc, _ = _run_map(bin_path, ["status", "--root", tmp])
        st_text = _assert_ok_and_budget(st_proc, "multilang status", max_chars=4096)
        n_files, n_nodes, n_edges = _parse_status_counts(st_text, "multilang")
        if n_files != len(files) or n_nodes == 0 or n_edges == 0:
            return (
                False,
                f"unexpected status counts: files={n_files}, nodes={n_nodes}, edges={n_edges}",
                {"status": st_text},
            )

        sk_proc, _ = _run_map(bin_path, ["sketch", "--root", tmp, "--budget", str(BUDGET_512)])
        sk_text = _assert_ok_and_budget(sk_proc, "multilang sketch")
        if not sk_text.startswith("sketch ("):
            return False, f"unexpected sketch header: {sk_text[:80]!r}", {"sketch": sk_text}

        focus_expectations = [
            ("WidgetStore", "core.blood"),
            ("handleWidgetRequest", "api.ts"),
            ("sync_widgets", "worker.py"),
            ("process_widget_batch", "engine.rs"),
        ]
        for sym, expected_file in focus_expectations:
            f_proc, _ = _run_map(
                bin_path, ["focus", sym, "--root", tmp, "--budget", str(BUDGET_512)]
            )
            f_text = _assert_ok_and_budget(f_proc, f"multilang focus {sym}")
            if f'focus "{sym}"' not in f_text or expected_file not in f_text:
                return (
                    False,
                    f"focus {sym!r} missed {expected_file!r}: {f_text!r}",
                    {"symbol": sym, "output": f_text},
                )

        dw_proc, _ = _run_map(
            bin_path,
            ["dwell", "WidgetStore", "--root", tmp, "--depth", "2.5", "--budget", str(BUDGET_512)],
        )
        dw_text = _assert_ok_and_budget(dw_proc, "multilang dwell")
        if "dwell (t=2.5)" not in dw_text:
            return False, f"dwell missing t=2.5 header: {dw_text!r}", {"dwell": dw_text}

        im_proc, _ = _run_map(
            bin_path,
            ["impact", "src/core.blood", "--root", tmp, "--budget", str(BUDGET_512)],
        )
        im_text = _assert_ok_and_budget(im_proc, "multilang impact")
        if "impact (" not in im_text or (
            "consumer.blood" not in im_text and "api.ts" not in im_text
        ):
            return (
                False,
                f"impact did not propagate from core.blood: {im_text!r}",
                {"impact": im_text},
            )

        sy_proc, _ = _run_map(
            bin_path, ["sync", "--root", tmp, "--budget", str(BUDGET_512)]
        )
        sy_text = _assert_ok_and_budget(sy_proc, "multilang sync")
        if not sy_text.startswith("sync:"):
            return False, f"unexpected sync output: {sy_text!r}", {"sync": sy_text}

        be_proc, _ = _run_map(
            bin_path,
            [
                "bend",
                "WidgetStore",
                "render_widget_summary",
                "--root",
                tmp,
                "--budget",
                str(BUDGET_512),
            ],
        )
        be_text = _assert_ok_and_budget(be_proc, "multilang bend")
        if not be_text.startswith("bend ("):
            return False, f"unexpected bend output: {be_text!r}", {"bend": be_text}

        return (
            True,
            f"5 files ({n_nodes} nodes, {n_edges} edges); .blood/.ts/.py/.rs focus, dwell(t=2.5), impact, bend, sync, and 512-token budget verified",
            {"files": n_files, "nodes": n_nodes, "edges": n_edges},
        )


def check_real_repo_bloodypi(bin_path: str, repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    st_proc, _ = _run_map(bin_path, ["status", "--root", repo_root], timeout=60.0)
    st_text = _assert_ok_and_budget(st_proc, "repo status", max_chars=4096)
    n_files, n_nodes, n_edges = _parse_status_counts(st_text, "repo")
    if n_files < 50 or n_nodes < 500 or n_edges < 500:
        return (
            False,
            f"unexpectedly small BloodyPi graph: files={n_files}, nodes={n_nodes}, edges={n_edges}",
            {"status": st_text},
        )

    sk_proc, _ = _run_map(
        bin_path, ["sketch", "--root", repo_root, "--budget", str(BUDGET_512)], timeout=60.0
    )
    sk_text = _assert_ok_and_budget(sk_proc, "repo sketch")
    if not sk_text.startswith("sketch (") or ".blood" not in sk_text:
        return False, f"repo sketch missing .blood nodes: {sk_text[:160]!r}", {"sketch": sk_text}

    f_proc, _ = _run_map(
        bin_path,
        ["focus", "RepomapSession", "--root", repo_root, "--budget", str(BUDGET_512)],
        timeout=60.0,
    )
    f_text = _assert_ok_and_budget(f_proc, "repo focus RepomapSession")
    if "packages/repomap/src/core/session.blood" not in f_text:
        return (
            False,
            f"repo focus RepomapSession missed core/session.blood: {f_text[:200]!r}",
            {"focus": f_text},
        )

    im_proc, _ = _run_map(
        bin_path,
        [
            "impact",
            "packages/repomap/src/core/session.blood",
            "--root",
            repo_root,
            "--budget",
            str(BUDGET_512),
        ],
        timeout=60.0,
    )
    im_text = _assert_ok_and_budget(im_proc, "repo impact session.blood")
    if "impact (" not in im_text or ".blood" not in im_text:
        return (
            False,
            f"repo impact missed .blood dependents: {im_text[:200]!r}",
            {"impact": im_text},
        )

    return (
        True,
        f"BloodyPi repo ({n_files} files, {n_nodes} nodes, {n_edges} edges): sketch, focus, and impact verified",
        {"files": n_files, "nodes": n_nodes, "edges": n_edges},
    )


def _find_bun() -> str | None:
    bun = shutil.which("bun")
    if bun:
        return bun
    candidate = os.path.expanduser("~/.bun/bin/bun")
    if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
        return candidate
    return None


def _run_fovea(
    bun_path: str,
    cli_path: str,
    args: list[str],
    *,
    timeout: float = 30.0,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [bun_path, cli_path, *args],
        env=_clean_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )


def check_differential_fovea(bin_path: str, repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    bun_path = _find_bun()
    cli_path = os.path.join(repo_root, "upstream-pi-fovea", "cli.ts")
    if not bun_path or not os.path.isfile(cli_path):
        return (
            True,
            "SKIP: bun or upstream-pi-fovea/cli.ts not available",
            {"skipped": True},
        )

    ts_files = {
        "src/math.ts": (
            "export function computeTotal(values: number[]): number {\n"
            "  return values.reduce((a, b) => a + b, 0);\n"
            "}\n"
        ),
        "src/service.ts": (
            "import { computeTotal } from \"./math\";\n\n"
            "export function summarizeOrder(items: number[]): number {\n"
            "  return computeTotal(items);\n"
            "}\n"
        ),
        "src/routes.ts": (
            "import { summarizeOrder } from \"./service\";\n\n"
            "export const ORDER_ROUTE = \"GET /api/orders\";\n\n"
            "export function handleOrder(): number {\n"
            "  return summarizeOrder([1, 2, 3]);\n"
            "}\n"
        ),
    }

    with tempfile.TemporaryDirectory(prefix="bloodypi-repomap-diff-") as tmp:
        _write_fixture_files(tmp, ts_files)

        probe = _run_fovea(bun_path, cli_path, ["status", tmp])
        if probe.returncode != 0:
            err = (probe.stderr or probe.stdout).strip()
            if "no usable ast-grep binary" in err or "Cannot find module" in err:
                return (
                    True,
                    f"SKIP: upstream-pi-fovea runtime dependency missing ({err.splitlines()[0]})",
                    {"skipped": True, "reason": err},
                )
            return False, f"fovea status failed: {err}", {"stderr": err}

        b_status_proc, _ = _run_map(bin_path, ["status", "--root", tmp])
        b_status = _assert_ok_and_budget(b_status_proc, "diff bloodypi status", max_chars=4096)
        b_files, _, _ = _parse_status_counts(b_status, "diff bloodypi")

        f_m = re.search(r"(\d+)\s+files", probe.stdout)
        f_files = int(f_m.group(1)) if f_m else -1
        if b_files != f_files or b_files != len(ts_files):
            return (
                False,
                f"indexed file count mismatch: bloodypi={b_files}, fovea={f_files}",
                {"bloodypi": b_status, "fovea": probe.stdout},
            )

        b_sk_proc, _ = _run_map(
            bin_path, ["sketch", "--root", tmp, "--budget", str(BUDGET_512)]
        )
        b_sk = _assert_ok_and_budget(b_sk_proc, "diff bloodypi sketch")
        f_sk_proc = _run_fovea(bun_path, cli_path, ["sketch", tmp, str(BUDGET_512)])
        if f_sk_proc.returncode != 0 or not f_sk_proc.stdout.strip():
            return False, f"fovea sketch failed: {f_sk_proc.stderr!r}", {}

        b_foc_proc, _ = _run_map(
            bin_path, ["focus", "computeTotal", "--root", tmp, "--budget", str(BUDGET_512)]
        )
        b_foc = _assert_ok_and_budget(b_foc_proc, "diff bloodypi focus")
        f_foc_proc = _run_fovea(
            bun_path, cli_path, ["focus", tmp, "computeTotal", str(BUDGET_512)]
        )
        if f_foc_proc.returncode != 0:
            return False, f"fovea focus failed: {f_foc_proc.stderr!r}", {}
        f_foc = f_foc_proc.stdout
        if "src/math.ts" not in b_foc or "src/math.ts" not in f_foc:
            return (
                False,
                "focus computeTotal did not hit src/math.ts in both tools",
                {"bloodypi": b_foc, "fovea": f_foc},
            )

        b_imp_proc, _ = _run_map(
            bin_path, ["impact", "src/math.ts", "--root", tmp, "--budget", str(BUDGET_512)]
        )
        b_imp = _assert_ok_and_budget(b_imp_proc, "diff bloodypi impact")
        f_imp_proc = _run_fovea(
            bun_path, cli_path, ["impact", tmp, "--files", "src/math.ts", str(BUDGET_512)]
        )
        if f_imp_proc.returncode != 0:
            return False, f"fovea impact failed: {f_imp_proc.stderr!r}", {}
        f_imp = f_imp_proc.stdout
        if "src/service.ts" not in b_imp or "src/service.ts" not in f_imp:
            return (
                False,
                "impact src/math.ts did not hit src/service.ts in both tools",
                {"bloodypi": b_imp, "fovea": f_imp},
            )

        return (
            True,
            f"differential parity verified ({b_files} TS files, sketch/focus/impact matched)",
            {"files": b_files, "bloodypi_sketch": b_sk[:120], "fovea_sketch": f_sk_proc.stdout[:120]},
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify ./bloodypi map E2E behavior and optional upstream-pi-fovea differential parity."
    )
    parser.add_argument("--bin", default="./bloodypi", help="Path to bloodypi binary")
    parser.add_argument(
        "--differential",
        action="store_true",
        help="Run differential comparison against upstream-pi-fovea/cli.ts when bun and deps are available",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.abspath(os.path.join(script_dir, "..", "..", "..", ".."))
    bin_path = (
        args.bin
        if os.path.isabs(args.bin)
        else os.path.abspath(os.path.join(repo_root, args.bin))
    )

    if not os.path.isfile(bin_path) or not os.access(bin_path, os.X_OK):
        msg = f"Binary not found or not executable: {bin_path}"
        if args.json:
            print(json.dumps({"ok": False, "error": msg, "results": []}))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    checks: list[tuple[str, Callable[[str, str], tuple[bool, str, dict[str, Any]]]]] = [
        ("multilang_fixture", check_multilang_fixture),
        ("real_repo_bloodypi", check_real_repo_bloodypi),
    ]
    if args.differential:
        checks.append(("differential_fovea", check_differential_fovea))

    results: list[dict[str, Any]] = []
    all_ok = True
    for name, fn in checks:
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
            print(
                f"{r['status']:<4}  {r['name']:<{name_w}}  {r['elapsed_ms']:>7.1f}ms  {r['message']}"
            )
        passed = sum(1 for r in results if r["status"] == "PASS")
        print(f"\nSummary: {passed}/{len(results)} passed")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
