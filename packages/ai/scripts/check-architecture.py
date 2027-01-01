#!/usr/bin/env python3
"""Check packages/ai/src architecture: SCC cycles, namespace-to-path alignment, and reachability.

Usage:
  check-architecture.py [--root REPO_ROOT] [--json]
                        [--max-sccs N] [--max-mismatches N] [--max-unreachable N]
                        [--strict]

Exit 0 when all enabled thresholds pass (or when none are set); exit 1 otherwise.
"""
from __future__ import annotations

import argparse
from collections import deque
import json
import pathlib
import re
import sys

PKG = "pi_ai"
# Modules intentionally kept in packages/ai/src solely for tests and offline SDK examples.
TEST_FIXTURE_NAMESPACES = frozenset({"pi_ai.providers.faux"})
NAMESPACE_DECL_RE = re.compile(r"^\s*namespace\s+([A-Za-z0-9_.]+)")
TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])(pi_ai(?:\.[A-Za-z0-9_]+)*)(?![A-Za-z0-9_])")


def expected_namespace(rel_src: pathlib.PurePosixPath) -> str:
    parts = list(rel_src.with_suffix("").parts)
    if parts[-1] == "lib":
        parts = parts[:-1]
    return ".".join([PKG] + parts)


def strip_line_noise(line: str) -> str:
    """Remove // comments and same-line string/char literals without shifting lines."""
    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == "/" and i + 1 < n and line[i + 1] == "/":
            break
        # Raw string literal: r"..." (not preceded by an identifier character).
        if (
            ch == "r"
            and i + 1 < n
            and line[i + 1] == '"'
            and (i == 0 or not (line[i - 1].isalnum() or line[i - 1] == "_"))
        ):
            out.append(" ")
            i += 2
            while i < n and line[i] != '"':
                i += 1
            if i < n:
                i += 1
            continue
        if ch == '"':
            out.append(" ")
            i += 1
            escaped = False
            while i < n:
                c = line[i]
                i += 1
                if escaped:
                    escaped = False
                elif c == "\\":
                    escaped = True
                elif c == '"':
                    break
            continue
        if ch == "'":
            # Skip single-line char literals such as '"' or '\'' so they do not start strings.
            j = i + 1
            if j < n and line[j] == "\\":
                j += 2
            else:
                j += 1
            if j < n and line[j] == "'":
                out.append(" ")
                i = j + 1
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def extract_refs(text: str, declared: set[str]) -> set[str]:
    refs: set[str] = set()
    for line in text.splitlines():
        if NAMESPACE_DECL_RE.match(line):
            continue
        code = strip_line_noise(line)
        if PKG not in code:
            continue
        for match in TOKEN_RE.finditer(code):
            parts = match.group(1).split(".")
            for length in range(len(parts), 0, -1):
                cand = ".".join(parts[:length])
                if cand in declared:
                    refs.add(cand)
                    break
    return refs


def tarjan_sccs(nodes: list[str], graph: dict[str, set[str]]) -> list[list[str]]:
    index = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    sccs: list[list[str]] = []

    def strongconnect(v: str) -> None:
        nonlocal index
        indices[v] = index
        lowlink[v] = index
        index += 1
        stack.append(v)
        on_stack.add(v)

        for w in sorted(graph.get(v, ())):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])

        if lowlink[v] == indices[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                comp.sort()
                sccs.append(comp)

    for node in sorted(nodes):
        if node not in indices:
            strongconnect(node)

    sccs.sort(key=lambda comp: (-len(comp), comp[0]))
    return sccs


def analyze(root: pathlib.Path) -> dict[str, object]:
    ai_src = root / "packages/ai/src"
    if not ai_src.is_dir():
        raise FileNotFoundError(f"{ai_src} not found")

    sources = sorted(ai_src.rglob("*.blood"))
    file_texts: dict[pathlib.Path, str] = {}
    ns_to_path: dict[str, str] = {}
    duplicate_namespaces: list[dict[str, str]] = []
    missing_namespace_files: list[str] = []
    mismatches: list[dict[str, str]] = []

    for path in sources:
        rel_repo = path.relative_to(root).as_posix()
        rel_src = pathlib.PurePosixPath(path.relative_to(ai_src).as_posix())
        text = path.read_text(encoding="utf-8")
        file_texts[path] = text

        decl_match = None
        for line in text.splitlines():
            m = NAMESPACE_DECL_RE.match(line)
            if m:
                decl_match = m
                break
        if not decl_match:
            missing_namespace_files.append(rel_repo)
            continue

        ns = decl_match.group(1)
        if ns in ns_to_path:
            duplicate_namespaces.append(
                {"namespace": ns, "path": rel_repo, "first_path": ns_to_path[ns]}
            )
        else:
            ns_to_path[ns] = rel_repo

        want = expected_namespace(rel_src)
        if ns != want:
            mismatches.append({"path": rel_repo, "actual": ns, "expected": want})

    declared = set(ns_to_path.keys())
    graph: dict[str, set[str]] = {ns: set() for ns in declared}
    for path, text in file_texts.items():
        decl_ns = None
        for line in text.splitlines():
            m = NAMESPACE_DECL_RE.match(line)
            if m:
                decl_ns = m.group(1)
                break
        if not decl_ns:
            continue
        for ref in extract_refs(text, declared):
            if ref != decl_ns:
                graph[decl_ns].add(ref)

    scc_nodes = tarjan_sccs(list(declared), graph)
    sccs: list[dict[str, object]] = []
    for comp in scc_nodes:
        comp_set = set(comp)
        edges = [
            [u, v]
            for u in comp
            for v in sorted(graph.get(u, ()))
            if v in comp_set and v != u
        ]
        sccs.append({"size": len(comp), "nodes": comp, "edges": edges})

    downstream_roots: set[str] = set()
    # The package root namespace (src/lib.blood) is a public entry point even when callers import submodules directly.
    if PKG in declared:
        downstream_roots.add(PKG)
    downstream_files_scanned = 0
    packages_dir = root / "packages"
    for pkg_dir in sorted(packages_dir.iterdir()) if packages_dir.is_dir() else []:
        if not pkg_dir.is_dir() or pkg_dir.name == "ai":
            continue
        src_dir = pkg_dir / "src"
        if not src_dir.is_dir():
            continue
        for path in sorted(src_dir.rglob("*.blood")):
            rel_parts = path.relative_to(root).parts
            if "test" in rel_parts or "examples" in rel_parts:
                continue
            downstream_files_scanned += 1
            text = path.read_text(encoding="utf-8")
            downstream_roots.update(extract_refs(text, declared))

    reachable: set[str] = set(downstream_roots)
    queue: deque[str] = deque(sorted(downstream_roots))
    while queue:
        cur = queue.popleft()
        for nxt in sorted(graph.get(cur, ())):
            if nxt not in reachable:
                reachable.add(nxt)
                queue.append(nxt)

    unreached = sorted(declared - reachable)
    test_fixtures = [
        {"namespace": ns, "path": ns_to_path[ns]}
        for ns in unreached
        if ns in TEST_FIXTURE_NAMESPACES
    ]
    unreachable = [
        {"namespace": ns, "path": ns_to_path[ns]}
        for ns in unreached
        if ns not in TEST_FIXTURE_NAMESPACES
    ]

    return {
        "files_scanned": len(sources),
        "namespaces": len(declared),
        "missing_namespace_files": missing_namespace_files,
        "duplicate_namespaces": duplicate_namespaces,
        "downstream_files_scanned": downstream_files_scanned,
        "downstream_roots": sorted(downstream_roots),
        "scc_count": len(sccs),
        "sccs": sccs,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "unreachable_count": len(unreachable),
        "unreachable": unreachable,
        "test_fixture_count": len(test_fixtures),
        "test_fixtures": test_fixtures,
    }


def evaluate_thresholds(
    report: dict[str, object],
    max_sccs: int | None,
    max_mismatches: int | None,
    max_unreachable: int | None,
    strict: bool,
) -> tuple[dict[str, int | None], list[str]]:
    thresholds: dict[str, int | None] = {
        "max_sccs": 0 if (strict and max_sccs is None) else max_sccs,
        "max_mismatches": 0 if (strict and max_mismatches is None) else max_mismatches,
        "max_unreachable": 0 if (strict and max_unreachable is None) else max_unreachable,
    }
    violations: list[str] = []
    checks = (
        ("max_sccs", "scc_count", "SCCs"),
        ("max_mismatches", "mismatch_count", "namespace mismatches"),
        ("max_unreachable", "unreachable_count", "unreachable namespaces"),
    )
    for tkey, rkey, label in checks:
        limit = thresholds[tkey]
        if limit is not None:
            actual = int(report[rkey])
            if actual > limit:
                violations.append(f"{label}: {actual} > {limit}")
    if report["missing_namespace_files"]:
        violations.append(
            f"missing namespace declarations: {len(report['missing_namespace_files'])}"
        )
    if report["duplicate_namespaces"]:
        violations.append(
            f"duplicate namespace declarations: {len(report['duplicate_namespaces'])}"
        )
    return thresholds, violations


def print_text(
    report: dict[str, object],
    thresholds: dict[str, int | None],
    violations: list[str],
) -> None:
    print(
        f"packages/ai/src: {report['files_scanned']} files, {report['namespaces']} namespaces, "
        f"{report['downstream_files_scanned']} downstream files ({len(report['downstream_roots'])} roots)"
    )
    print(
        f"summary: sccs={report['scc_count']} mismatches={report['mismatch_count']} "
        f"unreachable={report['unreachable_count']} test_fixtures={report['test_fixture_count']}"
    )

    if report["missing_namespace_files"]:
        print(f"\n[missing namespaces] {len(report['missing_namespace_files'])}")
        for path in report["missing_namespace_files"]:
            print(f"  {path}")

    if report["duplicate_namespaces"]:
        print(f"\n[duplicate namespaces] {len(report['duplicate_namespaces'])}")
        for dup in report["duplicate_namespaces"]:
            print(f"  {dup['namespace']}: {dup['path']} (first: {dup['first_path']})")

    sccs = report["sccs"]
    if sccs:
        print(f"\n[sccs] {len(sccs)} (size > 1)")
        for idx, scc in enumerate(sccs, 1):
            nodes = scc["nodes"]
            edges = scc["edges"]
            print(f"  SCC {idx} ({scc['size']} nodes, {len(edges)} internal edges):")
            print(f"    nodes: {', '.join(nodes)}")
            for src, dst in edges:
                print(f"    edge: {src} -> {dst}")

    mismatches = report["mismatches"]
    if mismatches:
        print(f"\n[mismatches] {len(mismatches)}")
        for item in mismatches:
            print(f"  {item['path']}: {item['actual']} != {item['expected']}")

    unreachable = report["unreachable"]
    if unreachable:
        print(f"\n[unreachable] {len(unreachable)}")
        for item in unreachable:
            print(f"  {item['namespace']} ({item['path']})")

    test_fixtures = report["test_fixtures"]
    if test_fixtures:
        print(f"\n[test fixtures] {len(test_fixtures)} (used by tests/examples, not production src/)")
        for item in test_fixtures:
            print(f"  {item['namespace']} ({item['path']})")

    if any(v is not None for v in thresholds.values()):
        status = "FAIL" if violations else "OK"
        print(f"\n[gate] {status} thresholds={thresholds}")
        for v in violations:
            print(f"  violation: {v}")


def main() -> int:
    default_root = pathlib.Path(__file__).resolve().parents[3]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(default_root))
    ap.add_argument("--json", action="store_true", dest="as_json")
    ap.add_argument("--max-sccs", type=int, default=None)
    ap.add_argument("--max-mismatches", type=int, default=None)
    ap.add_argument("--max-unreachable", type=int, default=None)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    try:
        report = analyze(pathlib.Path(args.root).resolve())
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    thresholds, violations = evaluate_thresholds(
        report,
        args.max_sccs,
        args.max_mismatches,
        args.max_unreachable,
        args.strict,
    )

    if args.as_json:
        payload = dict(report)
        payload["thresholds"] = thresholds
        payload["violations"] = violations
        payload["ok"] = len(violations) == 0
        print(json.dumps(payload, indent=2))
    else:
        print_text(report, thresholds, violations)

    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
