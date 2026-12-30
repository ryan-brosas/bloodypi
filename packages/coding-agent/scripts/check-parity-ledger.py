#!/usr/bin/env python3
"""Verify 100% file-level parity ledger coverage against upstream-pi/packages/coding-agent/.

Usage: check-parity-ledger.py [--root REPO_ROOT] [--ledger PATH]
Exit 0 when every upstream file is classified with valid status and existing targets, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

VALID_STATUSES = ("ported", "blood-native", "cross-package", "excluded")
TARGET_STATUSES = ("ported", "blood-native", "cross-package")
ALLOWED_ENTRY_KEYS = {"upstream", "status", "targets", "rationale", "notes"}


def load_ledger(path: pathlib.Path) -> dict:
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise ValueError("ledger root must be a JSON object")
    if doc.get("version") != 1:
        raise ValueError(f"unsupported ledger version: {doc.get('version')!r}")
    if not isinstance(doc.get("upstream_root"), str) or not doc["upstream_root"].strip():
        raise ValueError("upstream_root must be a non-empty string")
    if not isinstance(doc.get("entries"), list):
        raise ValueError("entries must be a JSON array")
    return doc


def list_upstream_files(upstream_dir: pathlib.Path) -> set[str]:
    if not upstream_dir.is_dir():
        raise FileNotFoundError(f"upstream directory not found: {upstream_dir}")
    return {
        p.relative_to(upstream_dir).as_posix()
        for p in upstream_dir.rglob("*")
        if p.is_file()
    }


def check_ledger(root: pathlib.Path, ledger_path: pathlib.Path) -> tuple[int, dict[str, int], list[str], list[str]]:
    errors: list[str] = []
    missing_targets: list[str] = []
    counts = {s: 0 for s in VALID_STATUSES}

    try:
        doc = load_ledger(ledger_path)
    except (OSError, ValueError) as exc:
        return 0, counts, [f"failed to load {ledger_path}: {exc}"], missing_targets

    upstream_dir = root / doc["upstream_root"]
    try:
        actual_files = list_upstream_files(upstream_dir)
    except FileNotFoundError as exc:
        return 0, counts, [str(exc)], missing_targets

    seen: dict[str, int] = {}
    for idx, entry in enumerate(doc["entries"]):
        loc = f"entries[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{loc}: entry must be an object")
            continue
        extra_keys = sorted(set(entry.keys()) - ALLOWED_ENTRY_KEYS)
        if extra_keys:
            errors.append(f"{loc}: unexpected keys {extra_keys}")

        upstream = entry.get("upstream")
        if not isinstance(upstream, str) or not upstream.strip() or upstream.startswith("/") or ".." in pathlib.PurePosixPath(upstream).parts:
            errors.append(f"{loc}: invalid upstream path {upstream!r}")
            continue
        if upstream in seen:
            errors.append(f"{loc}: duplicate entry for {upstream} (first at entries[{seen[upstream]}])")
            continue
        seen[upstream] = idx

        status = entry.get("status")
        if status not in VALID_STATUSES:
            errors.append(f"{upstream}: invalid status {status!r} (expected one of {VALID_STATUSES})")
            continue
        counts[status] += 1

        if status in TARGET_STATUSES:
            targets = entry.get("targets")
            if not isinstance(targets, list) or not targets:
                errors.append(f"{upstream}: status {status!r} requires non-empty targets list")
                continue
            for t in targets:
                if not isinstance(t, str) or not t.strip() or t.startswith("/") or ".." in pathlib.PurePosixPath(t).parts:
                    errors.append(f"{upstream}: invalid target path {t!r}")
                    continue
                if not (root / t).exists():
                    missing_targets.append(f"{upstream} -> {t}")
        else:
            rationale = entry.get("rationale")
            if not isinstance(rationale, str) or not rationale.strip():
                errors.append(f"{upstream}: status 'excluded' requires non-empty rationale")
            targets = entry.get("targets")
            if targets is not None and targets != []:
                errors.append(f"{upstream}: status 'excluded' must not list targets ({targets!r})")

    seen_set = set(seen.keys())
    unclassified = sorted(actual_files - seen_set)
    stale = sorted(seen_set - actual_files)
    for rel in unclassified:
        errors.append(f"unclassified upstream file: {rel}")
    for rel in stale:
        errors.append(f"stale ledger entry (not on disk): {rel}")

    return len(actual_files), counts, errors, missing_targets


def main() -> int:
    default_root = pathlib.Path(__file__).resolve().parents[3]
    default_ledger = pathlib.Path(__file__).resolve().with_name("parity-ledger.json")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(default_root), help="Repository root directory")
    ap.add_argument("--ledger", default=str(default_ledger), help="Path to parity-ledger.json")
    args = ap.parse_args()

    root = pathlib.Path(args.root).resolve()
    ledger_path = pathlib.Path(args.ledger).resolve()
    total, counts, errors, missing_targets = check_ledger(root, ledger_path)

    all_errors = list(errors)
    for mt in missing_targets:
        all_errors.append(f"missing target path: {mt}")

    summary = ", ".join(f"{k}={counts[k]}" for k in VALID_STATUSES)
    if all_errors:
        print(f"error: parity ledger failed ({len(all_errors)} issue(s); upstream={total}; {summary})", file=sys.stderr)
        for item in all_errors:
            print(f"  {item}", file=sys.stderr)
        return 1

    print(f"ok: parity ledger verified ({total} upstream files, 100% covered; {summary})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
