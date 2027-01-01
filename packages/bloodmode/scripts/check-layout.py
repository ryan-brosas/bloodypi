#!/usr/bin/env python3
"""Enforce packages/bloodmode src layout, 1:1 path-to-namespace, ownership headers, test layout, stubs/secrets, and verified layering.

Usage: check-layout.py [--root REPO_ROOT]
Exit 0 when clean, 1 with violations grouped by rule.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

PKG = "pi_bloodmode"
TODO_RE = re.compile(r"\b(TODO|FIXME)\b")
API_KEY_RE = re.compile(r"api_key\s*:\s*Option<\s*str\s*>")
TEST_BLOCK_RE = re.compile(r'^\s*(?:test|fuzz)\s+"', re.M)
NAMESPACE_RE = re.compile(r"^namespace\s+(\S+)", re.M)

FORBIDDEN_VERIFIED_DOMAINS = (
    "config",
    "protocol",
    "audit",
    "entropy",
    "compaction",
    "speculation",
    "registry",
    "components",
    "mesh",
    "state",
    "schema",
    "decisions",
    "programs",
    "memory",
    "exec",
    "actors",
    "daemon",
)
VERIFIED_FORBIDDEN_DOMAIN_RE = re.compile(
    r"\bpi_bloodmode\.(?:" + "|".join(FORBIDDEN_VERIFIED_DOMAINS) + r")\b"
)
VERIFIED_FORBIDDEN_IO_RE = re.compile(r"\b(?:std\.sys\.(?:Fs|Process)|http(?:\.[A-Za-z0-9_]+)?)\b")


def expected_namespace(rel: pathlib.PurePosixPath) -> str:
    parts = list(rel.with_suffix("").parts)
    if parts[-1] == "lib":
        parts = parts[:-1]
    return ".".join([PKG] + parts)


def strip_line_comment(line: str) -> str:
    in_str = False
    escaped = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            i += 1
            continue
        if ch == "/" and i + 1 < n and line[i + 1] == "/":
            return line[:i]
        i += 1
    return line


def check_layout(pkg: pathlib.Path, out: dict[str, list[str]]) -> tuple[int, int]:
    src = pkg / "src"
    tests = pkg / "scripts/test"

    if not (src / "lib.blood").is_file():
        out["1 src layout"].append("missing root entry: src/lib.blood")

    for entry in sorted(src.iterdir()):
        if entry.is_file() and entry.suffix == ".blood" and entry.name != "lib.blood":
            out["1 src layout"].append(f"src/{entry.name}: flat root module belongs in a domain subdirectory")

    sources = sorted(src.rglob("*.blood"))
    test_files = sorted(tests.rglob("*.blood")) if tests.is_dir() else []

    if not test_files:
        out["1 src layout"].append("no Blood tests found under scripts/test/")

    runtime_names: dict[str, pathlib.Path] = {}
    for f in sources:
        rel = f.relative_to(pkg)
        rel_src = pathlib.PurePosixPath(f.relative_to(src).as_posix())
        text = f.read_text(encoding="utf-8")
        lines = text.splitlines()

        if (
            f.name.endswith(("_test.blood", "_tests.blood", "_spec.blood"))
            or f.name == "tests.blood"
            or "tests" in rel.parts
            or TEST_BLOCK_RE.search(text)
        ):
            out["1 src layout"].append(f"{rel}: move tests to scripts/test/")

        if not lines or not lines[0].startswith("//"):
            out["3 line-1 comment"].append(f"{rel}: first line must be a // ownership comment")

        m = NAMESPACE_RE.search(text)
        namespace = m.group(1) if m else ""
        want = expected_namespace(rel_src)
        if namespace != want:
            out["2 namespace"].append(f"{rel}: found {namespace or 'none'}, want {want}")
        elif namespace in runtime_names:
            other = runtime_names[namespace].relative_to(pkg)
            out["2 namespace"].append(f"{rel}: duplicate namespace {namespace} (already declared in {other})")
        else:
            runtime_names[namespace] = f

        in_verified = len(rel_src.parts) >= 2 and rel_src.parts[0] == "verified"
        for n, line in enumerate(lines, 1):
            if TODO_RE.search(line):
                out["4 stubs and secrets"].append(f"{rel}:{n}: TODO/FIXME")
            code = strip_line_comment(line)
            if API_KEY_RE.search(code):
                out["4 stubs and secrets"].append(f"{rel}:{n}: raw api_key Option<str>, use std.Redacted")
            if in_verified:
                if VERIFIED_FORBIDDEN_DOMAIN_RE.search(code):
                    out["5 verified layering"].append(
                        f"{rel}:{n}: src/verified/ must not reference upper pi_bloodmode domain modules"
                    )
                if VERIFIED_FORBIDDEN_IO_RE.search(code):
                    out["5 verified layering"].append(
                        f"{rel}:{n}: src/verified/ must not reference std.sys.Fs, std.sys.Process, or http"
                    )

    valid_runtime_ns = set(runtime_names.keys())
    for f in test_files:
        rel = f.relative_to(pkg)
        rel_test = pathlib.PurePosixPath(f.relative_to(tests).as_posix())
        text = f.read_text(encoding="utf-8")
        lines = text.splitlines()

        is_helper = (
            f.name.endswith("_helpers.blood")
            or f.name == "helpers.blood"
            or "helpers" in rel_test.parts
        )
        if not f.name.endswith("_tests.blood") and not is_helper:
            out["1 src layout"].append(
                f"{rel}: files under scripts/test/ must be *_tests.blood or test helpers"
            )

        if not lines or not lines[0].startswith("//"):
            out["3 line-1 comment"].append(f"{rel}: first line must be a // ownership comment")

        m = NAMESPACE_RE.search(text)
        namespace = m.group(1) if m else ""
        allowed_suffixes = {
            f.stem,
            f.stem.removesuffix("_tests"),
            f.stem.removesuffix("_helpers"),
        }
        if namespace not in valid_runtime_ns and not (
            namespace.startswith(PKG + ".") and namespace.rsplit(".", 1)[-1] in allowed_suffixes
        ):
            out["2 namespace"].append(
                f"{rel}: found {namespace or 'none'}, expected a runtime namespace or matching {PKG}.* test namespace"
            )

        for n, line in enumerate(lines, 1):
            if TODO_RE.search(line):
                out["4 stubs and secrets"].append(f"{rel}:{n}: TODO/FIXME")
            code = strip_line_comment(line)
            if API_KEY_RE.search(code):
                out["4 stubs and secrets"].append(f"{rel}:{n}: raw api_key Option<str>, use std.Redacted")

    return len(sources), len(test_files)


def main() -> int:
    default_root = pathlib.Path(__file__).resolve().parents[3]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(default_root))
    args = ap.parse_args()

    root = pathlib.Path(args.root).resolve()
    pkg = root / "packages/bloodmode"
    if not (pkg / "src").is_dir():
        print(f"error: {pkg / 'src'} not found", file=sys.stderr)
        return 1

    rules = [
        "1 src layout",
        "2 namespace",
        "3 line-1 comment",
        "4 stubs and secrets",
        "5 verified layering",
    ]
    out: dict[str, list[str]] = {k: [] for k in rules}

    n_src, n_tests = check_layout(pkg, out)
    bad = sum(len(v) for v in out.values())
    if bad:
        for rule, items in out.items():
            if items:
                print(f"[rule {rule}] {len(items)} violation(s)")
                for item in items:
                    print(f"  {item}")
        return 1

    print(f"ok: bloodmode layout verified ({n_src} src .blood files, {n_tests} test .blood files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
