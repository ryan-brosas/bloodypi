#!/usr/bin/env python3
"""E2E verification for `bloodypi review` (`pi_review`) and optional differential parity against `contour` (stdlib only)."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable

from _verify_env import clean_base_env as _clean_env

BUDGET_512 = 512
MAX_CHARS_512 = BUDGET_512 * 4

REQUIRED_REPORT_KEYS = {
    "schemaVersion",
    "id",
    "root",
    "target",
    "baseline",
    "snapshot",
    "changed",
    "before",
    "after",
    "regions",
    "findings",
    "totalFindings",
    "blockingFindings",
    "coverage",
    "configHash",
}

REQUIRED_TOTALS_KEYS = {
    "sloc",
    "functions",
    "decisions",
    "mass",
    "complexMass",
    "erosion",
    "flaggedLines",
    "cloneLines",
    "verboseLines",
    "verbosity",
}


def _env_with_bin(bin_path: str) -> dict[str, str]:
    env = _clean_env()
    bin_dir = os.path.dirname(os.path.abspath(bin_path))
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
    return env


def _run_cmd(
    cmd: list[str],
    *,
    cwd: str | None = None,
    env: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=env if env is not None else _clean_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )


def _git(cwd: str, args: list[str], *, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return _run_cmd(["git", *args], cwd=cwd, env=env)


def _init_git_repo(root: str, files: dict[str, str]) -> None:
    _git(root, ["init", "-q"])
    _git(root, ["config", "user.email", "verify@bloodypi.local"])
    _git(root, ["config", "user.name", "BloodyPi Verify"])
    _write_files(root, files)
    p_add = _git(root, ["add", "."])
    if p_add.returncode != 0:
        raise AssertionError(f"git add failed: {p_add.stderr!r}")
    p_commit = _git(root, ["commit", "-q", "-m", "init"])
    if p_commit.returncode != 0:
        raise AssertionError(f"git commit failed: {p_commit.stderr!r}")


def _write_files(root: str, files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)


def _parse_json_output(proc: subprocess.CompletedProcess[str], label: str) -> dict[str, Any]:
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(
            f"{label} produced invalid JSON (rc={proc.returncode}): {exc}; stdout={proc.stdout[:240]!r}; stderr={proc.stderr!r}"
        ) from exc
    if not isinstance(data, dict):
        raise AssertionError(f"{label} JSON root is not an object")
    return data


def _blood_regression_files() -> tuple[dict[str, str], dict[str, str]]:
    base = {
        "src/core.blood": (
            "namespace app.core\n\n"
            "pub fn base(x: u64) -> u64 {\n"
            "    x + 1u64\n"
            "}\n"
        ),
        "src/mod_a.blood": (
            "namespace app.mod_a\n\n"
            "pub fn ping() -> u64 {\n"
            "    1u64\n"
            "}\n"
        ),
        "src/mod_b.blood": (
            "namespace app.mod_b\n\n"
            "pub fn pong() -> u64 {\n"
            "    2u64\n"
            "}\n"
        ),
    }
    dup_body = (
        "    let a = x + 1u64\n"
        "    let b = a * 2u64\n"
        "    let c = b + 3u64\n"
        "    let d = c * 4u64\n"
        "    let e = d + 5u64\n"
        "    let f = e * 6u64\n"
        "    a + b + c + d + e + f"
    )
    regressed = {
        "src/core.blood": (
            "namespace app.core\n\n"
            "pub fn complex_effectful(x: u64) -> u64 needs { std.sys.Fs } fails { str } {\n"
            "    if x == 1u64 { return 1u64 }\n"
            "    if x == 2u64 { return 2u64 }\n"
            "    if x == 3u64 { return 3u64 }\n"
            "    if x == 4u64 { return 4u64 }\n"
            "    if x == 5u64 { return 5u64 }\n"
            "    if x == 6u64 { return 6u64 }\n"
            "    if x == 7u64 { return 7u64 }\n"
            "    if x == 8u64 { return 8u64 }\n"
            "    if x == 9u64 { return 9u64 }\n"
            "    if x == 10u64 { return 10u64 }\n"
            "    if x == 11u64 { return 11u64 }\n"
            "    if x == 12u64 { return 12u64 }\n"
            "    0u64\n"
            "}\n\n"
            f"pub fn clone_one(x: u64) -> u64 {{\n{dup_body}\n}}\n\n"
            f"pub fn clone_two(x: u64) -> u64 {{\n{dup_body}\n}}\n"
        ),
        "src/mod_a.blood": (
            "namespace app.mod_a\n"
            "import app.mod_b\n\n"
            "pub fn ping() -> u64 {\n"
            "    app.mod_b.pong()\n"
            "}\n"
        ),
        "src/mod_b.blood": (
            "namespace app.mod_b\n"
            "import app.mod_a\n\n"
            "pub fn pong() -> u64 {\n"
            "    app.mod_a.ping()\n"
            "}\n"
        ),
    }
    return base, regressed


def check_blood_structural_regressions(bin_path: str, _repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    base, regressed = _blood_regression_files()
    with tempfile.TemporaryDirectory(prefix="bloodypi-review-blood-") as tmp:
        _init_git_repo(tmp, base)
        _write_files(tmp, regressed)
        p_add = _git(tmp, ["add", "."])
        if p_add.returncode != 0:
            return False, f"git add failed: {p_add.stderr!r}", {}

        p_staged = _run_cmd([bin_path, "review", "--staged", "--json", "--root", tmp])
        if p_staged.returncode != 0:
            return (
                False,
                f"--staged exited {p_staged.returncode}: stderr={p_staged.stderr!r}",
                {"stdout": p_staged.stdout[:240]},
            )
        staged_json = _parse_json_output(p_staged, "blood staged")
        staged_cats = {f.get("category") for f in staged_json.get("findings", [])}
        expected = {"complexity", "duplication", "cycle"}
        if not expected.issubset(staged_cats):
            return (
                False,
                f"--staged missing expected categories {sorted(expected - staged_cats)}: got {sorted(staged_cats)}",
                {"categories": sorted(staged_cats)},
            )

        p_commit = _git(tmp, ["commit", "-q", "-m", "regressions"])
        if p_commit.returncode != 0:
            return False, f"git commit failed: {p_commit.stderr!r}", {}

        p_range = _run_cmd([bin_path, "review", "--range", "HEAD~1..HEAD", "--json", "--root", tmp])
        if p_range.returncode != 0:
            return (
                False,
                f"--range HEAD~1..HEAD exited {p_range.returncode}: stderr={p_range.stderr!r}",
                {"stdout": p_range.stdout[:240]},
            )
        range_json = _parse_json_output(p_range, "blood range")
        range_cats = {f.get("category") for f in range_json.get("findings", [])}
        if not expected.issubset(range_cats):
            return (
                False,
                f"--range HEAD~1..HEAD missing expected categories {sorted(expected - range_cats)}: got {sorted(range_cats)}",
                {"categories": sorted(range_cats)},
            )

        return (
            True,
            f".blood complexity (needs/fails), duplication, and Kosaraju cycle verified on --staged and --range HEAD~1..HEAD",
            {"staged_categories": sorted(staged_cats), "range_categories": sorted(range_cats)},
        )


def check_pre_commit_hook(bin_path: str, _repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    base = {
        "src/ui.ts": "export const value = 1;\n",
        "src/db.ts": "export const db = 42;\n",
    }
    with tempfile.TemporaryDirectory(prefix="bloodypi-review-hook-") as tmp:
        _init_git_repo(tmp, base)
        policy_path = os.path.join(tmp, "policy.json")
        with open(policy_path, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "boundaries": [
                        {
                            "from": "src/ui.ts",
                            "to": "src/db.ts",
                            "reason": "ui cannot import db",
                        }
                    ]
                },
                fh,
            )

        env = _env_with_bin(bin_path)
        p_install = _run_cmd(
            [bin_path, "review", "--install-hook", "--policy", policy_path, "--root", tmp],
            cwd=tmp,
            env=env,
        )
        if p_install.returncode != 0:
            return (
                False,
                f"--install-hook exited {p_install.returncode}: stdout={p_install.stdout!r} stderr={p_install.stderr!r}",
                {},
            )

        hook_path = os.path.join(tmp, ".git", "hooks", "pre-commit")
        if not os.path.isfile(hook_path):
            return False, f"pre-commit hook was not created at {hook_path}", {}

        # Clean edit commit must succeed
        _write_files(tmp, {"src/ui.ts": "export const value = 2;\n"})
        _git(tmp, ["add", "src/ui.ts"], env=env)
        p_clean = _git(tmp, ["commit", "-m", "clean edit"], env=env)
        if p_clean.returncode != 0:
            return (
                False,
                f"clean git commit failed unexpectedly (rc={p_clean.returncode}): stdout={p_clean.stdout!r} stderr={p_clean.stderr!r}",
                {},
            )

        # Boundary-violating import must be blocked by the installed pre-commit hook (exit 2)
        _write_files(
            tmp,
            {"src/ui.ts": 'import { db } from "./db";\nexport const value = db;\n'},
        )
        _git(tmp, ["add", "src/ui.ts"], env=env)

        p_hook_direct = _run_cmd([hook_path], cwd=tmp, env=env)
        if p_hook_direct.returncode != 2:
            return (
                False,
                f"installed pre-commit hook exited {p_hook_direct.returncode} instead of 2 on boundary violation: stdout={p_hook_direct.stdout!r} stderr={p_hook_direct.stderr!r}",
                {},
            )

        p_blocked = _git(tmp, ["commit", "-m", "violate boundary"], env=env)
        if p_blocked.returncode == 0:
            return False, "git commit succeeded despite boundary violation with installed hook", {}

        # Uninstall hook and verify commit succeeds again
        p_uninstall = _run_cmd(
            [bin_path, "review", "--uninstall-hook", "--root", tmp],
            cwd=tmp,
            env=env,
        )
        if p_uninstall.returncode != 0:
            return (
                False,
                f"--uninstall-hook exited {p_uninstall.returncode}: stdout={p_uninstall.stdout!r} stderr={p_uninstall.stderr!r}",
                {},
            )
        if os.path.exists(hook_path):
            return False, f"pre-commit hook still exists after --uninstall-hook: {hook_path}", {}

        p_after = _git(tmp, ["commit", "-m", "after uninstall"], env=env)
        if p_after.returncode != 0:
            return (
                False,
                f"git commit after --uninstall-hook failed (rc={p_after.returncode}): stderr={p_after.stderr!r}",
                {},
            )

        return (
            True,
            "install-hook -> clean commit (0) -> boundary violation blocked (hook exit 2) -> uninstall-hook -> commit (0)",
            {"hook_path": hook_path},
        )


def check_json_schema_and_budget(bin_path: str, _repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    base, regressed = _blood_regression_files()
    with tempfile.TemporaryDirectory(prefix="bloodypi-review-schema-") as tmp:
        _init_git_repo(tmp, base)
        _write_files(tmp, regressed)
        _git(tmp, ["add", "."])

        p_json = _run_cmd([bin_path, "review", "--staged", "--json", "--root", tmp])
        if p_json.returncode != 0:
            return False, f"--staged --json exited {p_json.returncode}: {p_json.stderr!r}", {}
        data = _parse_json_output(p_json, "schema check")

        if data.get("schemaVersion") != 1:
            return False, f"expected schemaVersion=1, got {data.get('schemaVersion')!r}", {}
        missing_top = REQUIRED_REPORT_KEYS - set(data.keys())
        if missing_top:
            return False, f"JSON missing top-level keys: {sorted(missing_top)}", {}
        for side in ("before", "after"):
            totals = data.get(side)
            if not isinstance(totals, dict):
                return False, f"{side} is not an object", {}
            missing_totals = REQUIRED_TOTALS_KEYS - set(totals.keys())
            if missing_totals:
                return False, f"{side} missing Totals keys: {sorted(missing_totals)}", {}

        p_budget = _run_cmd(
            [bin_path, "review", "--staged", "--budget", str(BUDGET_512), "--root", tmp]
        )
        if p_budget.returncode != 0:
            return False, f"--budget {BUDGET_512} exited {p_budget.returncode}: {p_budget.stderr!r}", {}
        text = p_budget.stdout.rstrip("\n")
        if not text.strip():
            return False, f"--budget {BUDGET_512} returned empty output", {}
        if len(text) > MAX_CHARS_512:
            return (
                False,
                f"--budget {BUDGET_512} exceeded {MAX_CHARS_512} chars ({len(text)})",
                {"len": len(text)},
            )

        return (
            True,
            f"schemaVersion=1 validated and --budget {BUDGET_512} bounded ({len(text)} <= {MAX_CHARS_512} chars)",
            {"chars": len(text), "findings": len(data.get("findings", []))},
        )


def _find_contour_bin() -> str | None:
    found = shutil.which("contour")
    if found and os.access(found, os.X_OK):
        return found
    fallback = "/home/utopia/.bun/bin/contour"
    if os.path.isfile(fallback) and os.access(fallback, os.X_OK):
        return fallback
    return None


def check_differential_contour(bin_path: str, _repo_root: str) -> tuple[bool, str, dict[str, Any]]:
    contour_bin = _find_contour_bin()
    if contour_bin is None:
        return False, "contour binary not found on PATH or /home/utopia/.bun/bin/contour", {}

    dup_ts = (
        "  const a = x + 1;\n"
        "  const b = a * 2;\n"
        "  const c = b + 3;\n"
        "  const d = c * 4;\n"
        "  const e = d + 5;\n"
        "  const f = e * 6;\n"
        "  return a + b + c + d + e + f;\n"
    )

    scenarios: list[dict[str, Any]] = [
        {
            "name": "clean_edit",
            "base": {"src/app.ts": "export function add(a: number, b: number): number {\n  return a + b;\n}\n"},
            "staged": {"src/app.ts": "export function add(a: number, b: number): number {\n  const sum = a + b;\n  return sum;\n}\n"},
            "policy": None,
            "expected_rc": 0,
            "expected_cats": set(),
        },
        {
            "name": "high_complexity",
            "base": {"src/complex.ts": "export function decide(x: number): number {\n  return x;\n}\n"},
            "staged": {
                "src/complex.ts": (
                    "export function decide(x: number): number {\n"
                    "  if (x === 1) return 1;\n"
                    "  if (x === 2) return 2;\n"
                    "  if (x === 3) return 3;\n"
                    "  if (x === 4) return 4;\n"
                    "  if (x === 5) return 5;\n"
                    "  if (x === 6) return 6;\n"
                    "  if (x === 7) return 7;\n"
                    "  if (x === 8) return 8;\n"
                    "  if (x === 9) return 9;\n"
                    "  if (x === 10) return 10;\n"
                    "  if (x === 11) return 11;\n"
                    "  if (x === 12) return 12;\n"
                    "  return 0;\n"
                    "}\n"
                )
            },
            "policy": None,
            "expected_rc": 0,
            "expected_cats": {"complexity"},
        },
        {
            "name": "duplication",
            "base": {"src/dup.ts": "export function baseFn(x: number): number {\n  return x;\n}\n"},
            "staged": {
                "src/dup.ts": (
                    f"export function dupOne(x: number): number {{\n{dup_ts}}}\n\n"
                    f"export function dupTwo(x: number): number {{\n{dup_ts}}}\n"
                )
            },
            "policy": None,
            "expected_rc": 0,
            "expected_cats": {"duplication"},
        },
        {
            "name": "boundary_violation",
            "base": {
                "src/ui.ts": "export const value = 1;\n",
                "src/db.ts": "export const db = 42;\n",
            },
            "staged": {
                "src/ui.ts": 'import { db } from "./db";\nexport const value = db;\n',
            },
            "policy": {
                "boundaries": [
                    {
                        "from": "src/ui.ts",
                        "to": "src/db.ts",
                        "reason": "ui cannot import db",
                    }
                ]
            },
            "expected_rc": 2,
            "expected_cats": {"policy"},
        },
    ]

    summary: dict[str, Any] = {}
    for sc in scenarios:
        with tempfile.TemporaryDirectory(prefix=f"bloodypi-diff-{sc['name']}-") as tmp:
            _init_git_repo(tmp, sc["base"])
            _write_files(tmp, sc["staged"])
            _git(tmp, ["add", "."])

            extra: list[str] = []
            if sc["policy"] is not None:
                pol_path = os.path.join(tmp, "policy.json")
                with open(pol_path, "w", encoding="utf-8") as fh:
                    json.dump(sc["policy"], fh)
                extra = ["--policy", pol_path]

            p_b = _run_cmd([bin_path, "review", "--staged", "--json", "--root", tmp, *extra])
            p_c = _run_cmd([contour_bin, "review", "--staged", "--json", "--root", tmp, *extra])

            if p_b.returncode != sc["expected_rc"] or p_c.returncode != sc["expected_rc"]:
                return (
                    False,
                    f"{sc['name']}: exit code mismatch (expected={sc['expected_rc']}, bloodypi={p_b.returncode}, contour={p_c.returncode})",
                    {"bloodypi_stderr": p_b.stderr, "contour_stderr": p_c.stderr},
                )

            j_b = _parse_json_output(p_b, f"bloodypi {sc['name']}")
            j_c = _parse_json_output(p_c, f"contour {sc['name']}")

            for side in ("before", "after"):
                for metric in ("sloc", "functions"):
                    vb = j_b[side][metric]
                    vc = j_c[side][metric]
                    if vb != vc:
                        return (
                            False,
                            f"{sc['name']}: {side}.{metric} mismatch (bloodypi={vb}, contour={vc})",
                            {},
                        )

            cats_b = {f.get("category") for f in j_b.get("findings", [])}
            cats_c = {f.get("category") for f in j_c.get("findings", [])}
            if cats_b != cats_c or not sc["expected_cats"].issubset(cats_b):
                return (
                    False,
                    f"{sc['name']}: finding categories mismatch (expected>={sorted(sc['expected_cats'])}, bloodypi={sorted(cats_b)}, contour={sorted(cats_c)})",
                    {},
                )

            block_b = j_b.get("blockingFindings", 0) > 0
            block_c = j_c.get("blockingFindings", 0) > 0
            if block_b != block_c or block_b != (sc["expected_rc"] == 2):
                return (
                    False,
                    f"{sc['name']}: blocking semantics mismatch (bloodypi={j_b.get('blockingFindings')}, contour={j_c.get('blockingFindings')})",
                    {},
                )

            summary[sc["name"]] = {
                "rc": p_b.returncode,
                "after_sloc": j_b["after"]["sloc"],
                "after_functions": j_b["after"]["functions"],
                "categories": sorted(cats_b),
            }

    return (
        True,
        f"differential parity verified against contour ({len(scenarios)} TS scenarios: SLOC, functions, categories, exit codes)",
        summary,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify ./bloodypi review E2E behavior and optional contour differential parity."
    )
    parser.add_argument("--bin", default="./bloodypi", help="Path to bloodypi binary")
    parser.add_argument(
        "--differential",
        action="store_true",
        help="Run differential comparison against contour when available",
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
        ("blood_structural_regressions", check_blood_structural_regressions),
        ("pre_commit_hook_lifecycle", check_pre_commit_hook),
        ("json_schema_and_budget", check_json_schema_and_budget),
    ]
    if args.differential:
        checks.append(("differential_contour", check_differential_contour))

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
