#!/usr/bin/env python3
"""Enforce the packages/coding-agent package root, src layout, docs graph, schema, and parity invariants.

Usage: check-layout.py [--root REPO_ROOT] [--local] [--full] [--bin PATH]
Exit 0 when clean, 1 with violations grouped by rule.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import re
import stat
import subprocess
import sys

PKG_ENTRIES = {"package.blood", "README.md", "src", "schemas", "scripts", "examples"}
SCHEMAS = ("keybindings", "mcp", "models", "settings", "theme")
SCHEMA_KEYS = ("$schema", "$id", "$comment")
ROOT_ENTRIES = {
    "cli.blood", "config.blood", "index.blood", "main.blood", "migrations.blood",
    "package_manager_cli.blood", "rpc_entry.blood",
    "cli", "core", "extensions", "modes", "utils",
}
PKG = "pi_coding_agent"
TODO_RE = re.compile(r"\b(TODO|FIXME)\b")
API_KEY_RE = re.compile(r"api_key\s*:\s*Option<\s*str\s*>")
SRC_CITE_RE = re.compile(r"packages/(?:agent|ai|coding-agent|mcp|tui)/(?:src|scripts/test)/[A-Za-z0-9_./{},*-]*[A-Za-z0-9_/}]")
REL_CITE_RE = re.compile(r"(?<!/)\b(?:src/(?:cli|core|extensions|modes|utils|tests)|scripts/test)/[A-Za-z0-9_./{},*-]*[A-Za-z0-9_/}]")
# A link into Pi's upstream source tree is not a local filesystem reference.
WEB_URL_RE = re.compile(r"https?://[^\s)>`]+", re.I)
MD_LINK_RE = re.compile(r"\]\(([^)#?]+)(?:[?#][^)]*)?\)")
SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)


def expected_namespace(rel: pathlib.PurePosixPath) -> str:
    parts = list(rel.with_suffix("").parts)
    if parts[-1] == "lib":
        parts = parts[:-1]
    elif parts in (["cli"], ["index"], ["main"]):
        parts = []
    return ".".join([PKG] + parts)


def check_source(src: pathlib.Path, out: dict[str, list[str]]) -> int:
    present = {p.name for p in src.iterdir()}
    for extra in sorted(present - ROOT_ENTRIES):
        out["1 src root"].append(f"unexpected entry: src/{extra}")
    for missing in sorted(ROOT_ENTRIES - present):
        out["1 src root"].append(f"missing entry: src/{missing}")
    for name in ("codemode/tool.blood", "mcp/cli.blood", "tool_search/tool.blood"):
        if not (src / "extensions" / name).is_file():
            out["2 extension layout"].append(f"missing: src/extensions/{name}")
    for old in ("core/mcp", "core/tools/bloodmode", "core/tools/tool_search.blood", "cli/mcp.blood"):
        if (src / old).exists():
            out["2 extension layout"].append(f"src/{old} belongs under src/extensions/")
    for f in (src / "core/tools").glob("bloodmode_*.blood"):
        out["2 extension layout"].append(f"{f.relative_to(src)} belongs in extensions/codemode/")
    tests = src.parent / "scripts/test"
    sources = sorted(src.rglob("*.blood"))
    runtime_names = {expected_namespace(f.relative_to(src)) for f in sources}
    test_files = sorted(tests.rglob("*.blood"))
    if not test_files:
        out["1 src root"].append("no Blood tests found under scripts/test/")
    for f in sources + test_files:
        rel = f.relative_to(src.parent)
        text = f.read_text(encoding="utf-8")
        lines = text.splitlines()
        if not lines or not lines[0].startswith("//"):
            out["4 line-1 comment"].append(f"{rel}: first line must be a // ownership comment")
        m = re.search(r"^namespace\s+(\S+)", text, re.M)
        namespace = m.group(1) if m else ""
        if f.is_relative_to(src):
            if (f.name.endswith(("_test.blood", "_tests.blood", "_spec.blood")) or f.name == "tests.blood"
                    or "tests" in rel.parts or re.search(r'^\s*test\s+"', text, re.M)):
                out["1 src root"].append(f"{rel}: move tests to scripts/test/")
            want = expected_namespace(f.relative_to(src))
            if namespace != want:
                out["3 namespace"].append(f"{rel}: found {namespace or 'none'}, want {want}")
        else:
            if not f.name.endswith("_tests.blood"):
                out["1 src root"].append(f"{rel}: use *_tests.blood so lint recognizes test helpers")
            names = {f.stem, f.stem.removesuffix("_tests")}
            if namespace not in runtime_names and not (
                namespace.startswith(PKG + ".") and namespace.rsplit(".", 1)[-1] in names
            ):
                out["3 namespace"].append(f"{rel}: expected a runtime namespace or a matching test name")
        for n, line in enumerate(lines, 1):
            if TODO_RE.search(line):
                out["5 stubs and secrets"].append(f"{rel}:{n}: TODO/FIXME")
            if not line.lstrip().startswith("//") and API_KEY_RE.search(line):
                out["5 stubs and secrets"].append(f"{rel}:{n}: raw api_key Option<str>, use std.Redacted")
    return len(sources) + len(test_files)


def check_package_root(pkg: pathlib.Path, out: dict[str, list[str]]) -> None:
    present = {p.name for p in pkg.iterdir()}
    for extra in sorted(present - PKG_ENTRIES):
        out["0 package root"].append(f"unexpected entry: packages/coding-agent/{extra}")
    for missing in sorted(PKG_ENTRIES - present):
        out["0 package root"].append(f"missing entry: packages/coding-agent/{missing}")


def check_schemas(pkg: pathlib.Path, out: dict[str, list[str]]) -> int:
    found = 0
    for name in SCHEMAS:
        rel = f"schemas/{name}.schema.json"
        path = pkg / rel
        if not path.is_file():
            out["7 schemas"].append(f"missing: {rel}")
            continue
        mode = stat.S_IMODE(path.stat().st_mode)
        if mode != 0o644:
            out["7 schemas"].append(f"{rel}: mode {oct(mode)}, want 0o644")
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as e:
            out["7 schemas"].append(f"{rel}: invalid JSON ({e})")
            continue
        if not isinstance(doc, dict):
            out["7 schemas"].append(f"{rel}: top level must be a JSON object")
            continue
        found += 1
        for key in SCHEMA_KEYS:
            if key not in doc:
                out["7 schemas"].append(f"{rel}: missing {key}")
        defs = doc.get("$defs")
        if not isinstance(defs, dict) or not defs:
            out["7 schemas"].append(f"{rel}: missing or empty $defs")
    return found


def cited_paths(text: str, pattern: re.Pattern[str], prefix: str):
    for mo in pattern.finditer(WEB_URL_RE.sub("", text)):
        raw = mo.group(0)
        if any(c in raw for c in "{}*,"):
            continue
        yield raw if raw.startswith("packages/") else prefix + raw


def strip_fenced_code(text: str) -> str:
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```") or line.lstrip().startswith("~~~"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


def check_docs_catalog(root: pathlib.Path, out: dict[str, list[str]]) -> int:
    docs_dir = root / "docs"
    catalog_path = docs_dir / "docs.json"
    if not catalog_path.is_file():
        out["6 doc paths"].append("docs/docs.json: missing navigation catalog")
        return 0
    try:
        doc = json.loads(catalog_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        out["6 doc paths"].append(f"docs/docs.json: invalid JSON ({exc})")
        return 0
    if not isinstance(doc, dict):
        out["6 doc paths"].append("docs/docs.json: root must be a JSON object")
        return 0
    nav = doc.get("navigation")
    if not isinstance(nav, list) or not nav:
        out["6 doc paths"].append("docs/docs.json: navigation must be a non-empty array")
        return 0

    nav_paths: list[str] = []
    seen_paths: set[str] = set()
    seen_sections: set[str] = set()

    def walk_items(items: object, loc: str) -> None:
        if not isinstance(items, list) or not items:
            out["6 doc paths"].append(f"docs/docs.json: {loc} must be a non-empty array")
            return
        for idx, item in enumerate(items):
            iloc = f"{loc}[{idx}]"
            if not isinstance(item, dict):
                out["6 doc paths"].append(f"docs/docs.json: {iloc} must be an object")
                continue
            title = item.get("title")
            if not isinstance(title, str) or not title.strip():
                out["6 doc paths"].append(f"docs/docs.json: {iloc}.title must be a non-empty string")
            has_path = "path" in item
            has_items = "items" in item
            if has_path == has_items:
                out["6 doc paths"].append(f"docs/docs.json: {iloc} must define exactly one of 'path' or 'items'")
                continue
            if has_path:
                p = item["path"]
                if not isinstance(p, str) or not p.endswith(".md") or p.startswith("/") or ".." in pathlib.PurePosixPath(p).parts:
                    out["6 doc paths"].append(f"docs/docs.json: {iloc}.path invalid: {p!r}")
                    continue
                if p in seen_paths:
                    out["6 doc paths"].append(f"docs/docs.json: duplicate navigation target {p!r}")
                else:
                    seen_paths.add(p)
                    nav_paths.append(p)
                if not (docs_dir / p).is_file():
                    out["6 doc paths"].append(f"docs/docs.json: missing target docs/{p}")
            else:
                walk_items(item["items"], f"{iloc}.items")

    for sidx, section in enumerate(nav):
        sloc = f"navigation[{sidx}]"
        if not isinstance(section, dict):
            out["6 doc paths"].append(f"docs/docs.json: {sloc} must be an object")
            continue
        stitle = section.get("title")
        if not isinstance(stitle, str) or not stitle.strip():
            out["6 doc paths"].append(f"docs/docs.json: {sloc}.title must be a non-empty string")
        else:
            norm_sec = stitle.strip().lower()
            if norm_sec in seen_sections:
                out["6 doc paths"].append(f"docs/docs.json: duplicate root section {stitle!r}")
            seen_sections.add(norm_sec)
        walk_items(section.get("items"), f"{sloc}.items")

    actual_md = sorted(p.relative_to(docs_dir).as_posix() for p in docs_dir.rglob("*.md") if p.is_file())
    for orphan in sorted(set(actual_md) - seen_paths):
        out["6 doc paths"].append(f"docs/docs.json: orphaned doc page not listed in navigation: docs/{orphan}")

    slug_to_path: dict[str, str] = {}
    for rel in actual_md:
        slug = pathlib.PurePosixPath(rel).with_suffix("").as_posix().lower()
        if slug in slug_to_path:
            out["6 doc paths"].append(f"docs/docs.json: slug collision between docs/{slug_to_path[slug]} and docs/{rel}")
        else:
            slug_to_path[slug] = rel

    redirects = doc.get("redirects", [])
    if not isinstance(redirects, list):
        out["6 doc paths"].append("docs/docs.json: redirects must be an array")
    else:
        seen_from: set[str] = set()
        for ridx, redir in enumerate(redirects):
            if not isinstance(redir, dict):
                out["6 doc paths"].append(f"docs/docs.json: redirects[{ridx}] must be an object")
                continue
            rfrom = redir.get("from")
            rto = redir.get("to")
            if not isinstance(rfrom, str) or not rfrom.endswith(".md") or not isinstance(rto, str) or not rto.endswith(".md"):
                out["6 doc paths"].append(f"docs/docs.json: redirects[{ridx}] requires .md 'from' and 'to'")
                continue
            rfrom_slug = pathlib.PurePosixPath(rfrom).with_suffix("").as_posix().lower()
            if rfrom_slug in seen_from:
                out["6 doc paths"].append(f"docs/docs.json: duplicate redirect source {rfrom!r}")
            seen_from.add(rfrom_slug)
            if rfrom_slug in slug_to_path:
                out["6 doc paths"].append(f"docs/docs.json: redirect source {rfrom!r} collides with existing page docs/{slug_to_path[rfrom_slug]}")
            if not (docs_dir / rto).is_file():
                out["6 doc paths"].append(f"docs/docs.json: redirect target missing: docs/{rto}")

    return len(nav_paths)


def check_docs(root: pathlib.Path, out: dict[str, list[str]]) -> tuple[int, int]:
    catalog_pages = check_docs_catalog(root, out)
    docs = [root / "packages/coding-agent/README.md"]
    docs += [p for p in sorted((root / "docs").glob("*.md")) if p.name != "benchmarks.md"]
    total = 0
    for doc in docs:
        if not doc.exists():
            continue
        text = doc.read_text(encoding="utf-8")
        cites = list(cited_paths(text, SRC_CITE_RE, ""))
        if doc.name in ("README.md", "testing.md") and (doc.parent.name == "coding-agent" or doc.name == "testing.md"):
            cites += list(cited_paths(text, REL_CITE_RE, "packages/coding-agent/"))
        for cite in sorted(set(cites)):
            total += 1
            if not (root / cite).exists():
                out["6 doc paths"].append(f"{doc.relative_to(root)}: {cite} does not exist")

        prose = strip_fenced_code(text)
        for mo in MD_LINK_RE.finditer(prose):
            href = mo.group(1).strip()
            if not href or SCHEME_RE.match(href) or href.startswith("//") or href.startswith("/"):
                continue
            if not href.endswith(".md"):
                continue
            total += 1
            if not (doc.parent / href).resolve().is_file():
                out["6 doc paths"].append(f"{doc.relative_to(root)}: broken relative link -> {href}")
    return total, catalog_pages


def check_parity_ledger(root: pathlib.Path, out: dict[str, list[str]], *, compare_upstream: bool) -> int:
    script = root / "packages/coding-agent/scripts/check-parity-ledger.py"
    ledger = root / "packages/coding-agent/scripts/parity-ledger.json"
    if not script.is_file():
        out["8 parity ledger"].append("missing packages/coding-agent/scripts/check-parity-ledger.py")
        return 0
    if not ledger.is_file():
        out["8 parity ledger"].append("missing packages/coding-agent/scripts/parity-ledger.json")
        return 0
    spec = importlib.util.spec_from_file_location("check_parity_ledger", script)
    if spec is None or spec.loader is None:
        out["8 parity ledger"].append(f"failed to load {script}")
        return 0
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    total, _counts, errors, missing_targets = mod.check_ledger(root, ledger, compare_upstream=compare_upstream)
    for err in errors:
        out["8 parity ledger"].append(err)
    for mt in missing_targets:
        out["8 parity ledger"].append(f"missing target path: {mt}")
    return total


def check_full_gates(root: pathlib.Path, bin_path: pathlib.Path, out: dict[str, list[str]]) -> None:
    if not (bin_path.is_file() and os.access(bin_path, os.X_OK)):
        out["9 full gates"].append(f"binary not executable: {bin_path}")
        return
    env = dict(os.environ)
    env["BLOODYPI_BIN"] = str(bin_path.resolve())
    gates = [
        ("generate-schemas.sh --check", [str(root / "packages/coding-agent/scripts/generate-schemas.sh"), "--check"], 60),
        ("generate-references.sh --check", [str(root / "packages/coding-agent/scripts/generate-references.sh"), "--check"], 60),
        # A cold Blood database builds all SDK entry points in succession.
        ("examples/run-all.sh", [str(root / "packages/coding-agent/examples/run-all.sh")], 1800),
    ]
    for label, cmd, timeout_s in gates:
        try:
            proc = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=timeout_s)
        except subprocess.TimeoutExpired as exc:
            tail = (exc.stdout or b"").decode(errors="replace").splitlines()[-2:]
            out["9 full gates"].append(f"{label} timed out after {timeout_s}s: {' | '.join(tail)}")
            continue
        if proc.returncode != 0:
            tail = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip().splitlines()[-8:]
            out["9 full gates"].append(f"{label} failed (rc={proc.returncode}): {' | '.join(tail)}")


def main() -> int:
    default_root = pathlib.Path(__file__).resolve().parents[4]
    default_bin = os.environ.get("BLOODYPI_BIN") or "./bloodypi"
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(default_root))
    ap.add_argument("--local", action="store_true", help="Validate local paths and ledger entries without comparing an upstream checkout")
    ap.add_argument("--full", action="store_true", help="Also run generate-schemas --check, generate-references --check, and examples/run-all.sh")
    ap.add_argument("--bin", dest="bin_path", default=default_bin, help="Path to bloodypi binary (used with --full)")
    args = ap.parse_args()

    root = pathlib.Path(args.root).resolve()
    src = root / "packages/coding-agent/src"
    if not src.is_dir():
        print(f"error: {src} not found", file=sys.stderr)
        return 1

    rules = [
        "0 package root",
        "1 src root",
        "2 extension layout",
        "3 namespace",
        "4 line-1 comment",
        "5 stubs and secrets",
        "6 doc paths",
        "7 schemas",
        "8 parity ledger",
    ]
    if args.full:
        rules.append("9 full gates")
    out: dict[str, list[str]] = {k: [] for k in rules}

    n_files = check_source(src, out)
    n_refs, n_catalog = check_docs(root, out)
    check_package_root(src.parent, out)
    n_schemas = check_schemas(src.parent, out)
    n_parity = check_parity_ledger(root, out, compare_upstream=not args.local)

    if args.full:
        bin_path = pathlib.Path(args.bin_path)
        if not bin_path.is_absolute():
            bin_path = (pathlib.Path.cwd() / bin_path).resolve()
        check_full_gates(root, bin_path, out)

    bad = sum(len(v) for v in out.values())
    if bad:
        for rule, items in out.items():
            if items:
                print(f"[rule {rule}] {len(items)} violation(s)")
                for item in items:
                    print(f"  {item}")
        return 1

    suffix = ", full gates ok" if args.full else ""
    if args.local:
        suffix += ", local only"
    print(
        f"ok: coding-agent layout verified ({n_files} .blood files, {n_refs} doc refs, "
        f"{n_catalog} docs.json pages, {n_schemas} schemas, {n_parity} parity entries{suffix})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
