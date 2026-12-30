#!/usr/bin/env python3
"""Run independent external verification oracles against BloodyPi.

Oracles:
  1. Standalone Draft 2020-12 JSON Schema subset validator (zero pi_schema dependency)
     checking all 5 schemas/*.schema.json plus valid/invalid fixture agreement with
     `<bin> schemas validate <kind> <file>` and `<bin> schemas check`.
  2. Differential RPC check against upstream `pi` (when installed) in
     isolated tempdirs with zero network and fake HOME/agent dirs.
  3. Doc graph integrity (port of upstream documentation.test.ts) plus
     packages/coding-agent/scripts/generate-references.sh --check.

Usage: verify-external-oracles.py [--root REPO_ROOT] [--bin PATH] [--pi-bin PATH]
"""
from __future__ import annotations

import argparse
from decimal import Decimal
import json
import math
import os
import pathlib
import re
import selectors
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from typing import Any

SCHEMAS = ("keybindings", "mcp", "models", "settings", "theme")
SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"
SCHEMA_ID_BASE = "https://bloodypi.dev/schemas/"
SUPPORTED_SCHEMA_KEYWORDS = {
    "$schema",
    "$id",
    "$comment",
    "$defs",
    "$ref",
    "type",
    "enum",
    "const",
    "properties",
    "required",
    "additionalProperties",
    "patternProperties",
    "items",
    "minItems",
    "maxItems",
    "minLength",
    "maxLength",
    "pattern",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "multipleOf",
    "anyOf",
    "oneOf",
    "allOf",
    "deprecated",
    "default",
    "examples",
    "description",
    "title",
}
TYPEBOX_INTERNAL_RE = re.compile(r'"~[a-z]+"')
# A link into Pi's upstream source tree is not a local filesystem reference.
WEB_URL_RE = re.compile(r"https?://[^\s)>`]+", re.I)
MD_LINK_RE = re.compile(r"\]\(([^)#?]+)(?:[?#][^)]*)?\)")
PKG_CITE_RE = re.compile(r"packages/coding-agent/[A-Za-z0-9_./{},*-]*[A-Za-z0-9_/}]")
SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)


def json_equal(a: Any, b: Any) -> bool:
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(json_equal(a[k], b[k]) for k in a)
    return a == b


def matches_type(value: Any, expected: str) -> bool:
    if expected == "null":
        return value is None
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        if isinstance(value, bool):
            return False
        if isinstance(value, int):
            return True
        return isinstance(value, float) and math.isfinite(value) and value.is_integer()
    if expected == "number":
        return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    raise ValueError(f"unsupported JSON Schema type: {expected!r}")


class Draft202012Validator:
    """Strict standalone subset validator for JSON Schema Draft 2020-12."""

    def __init__(self, root_schema: dict[str, Any]):
        self.root = root_schema
        self.defs = root_schema.get("$defs", {}) if isinstance(root_schema.get("$defs"), dict) else {}

    def resolve_ref(self, ref: str) -> dict[str, Any]:
        prefix = "#/$defs/"
        if not ref.startswith(prefix):
            raise ValueError(f"unsupported $ref target (must start with {prefix}): {ref}")
        name = ref[len(prefix):]
        if "/" in name or name not in self.defs:
            raise ValueError(f"dangling $ref: {ref}")
        target = self.defs[name]
        if not isinstance(target, dict):
            raise ValueError(f"$defs.{name} must be a JSON object")
        return target

    def validate(self, instance: Any) -> list[str]:
        return self._validate_node(self.root, instance, "$", set())

    def _validate_node(
        self,
        schema: dict[str, Any],
        instance: Any,
        path: str,
        active_refs: set[tuple[str, int]],
    ) -> list[str]:
        errors: list[str] = []

        if "$ref" in schema:
            ref = schema["$ref"]
            if not isinstance(ref, str):
                return [f"{path}: $ref must be a string"]
            key = (ref, id(instance))
            if key in active_refs:
                return [f"{path}: $ref cycle detected at {ref}"]
            try:
                target = self.resolve_ref(ref)
            except ValueError as exc:
                return [f"{path}: {exc}"]
            errors.extend(self._validate_node(target, instance, path, active_refs | {key}))

        if "const" in schema and not json_equal(instance, schema["const"]):
            errors.append(f"{path}: expected const {schema['const']!r}, got {instance!r}")

        if "enum" in schema:
            if not any(json_equal(instance, candidate) for candidate in schema["enum"]):
                errors.append(f"{path}: value {instance!r} not in enum {schema['enum']!r}")

        if "type" in schema:
            expected = schema["type"]
            type_list = expected if isinstance(expected, list) else [expected]
            if not any(matches_type(instance, t) for t in type_list):
                errors.append(f"{path}: expected type {expected!r}, got {type(instance).__name__}")
                return errors

        if isinstance(instance, str):
            if "minLength" in schema and len(instance) < schema["minLength"]:
                errors.append(f"{path}: length {len(instance)} < minLength {schema['minLength']}")
            if "maxLength" in schema and len(instance) > schema["maxLength"]:
                errors.append(f"{path}: length {len(instance)} > maxLength {schema['maxLength']}")
            if "pattern" in schema and re.search(schema["pattern"], instance) is None:
                errors.append(f"{path}: string {instance!r} does not match pattern {schema['pattern']!r}")

        if not isinstance(instance, bool) and isinstance(instance, (int, float)):
            if "minimum" in schema and instance < schema["minimum"]:
                errors.append(f"{path}: {instance} < minimum {schema['minimum']}")
            if "maximum" in schema and instance > schema["maximum"]:
                errors.append(f"{path}: {instance} > maximum {schema['maximum']}")
            if "exclusiveMinimum" in schema and instance <= schema["exclusiveMinimum"]:
                errors.append(f"{path}: {instance} <= exclusiveMinimum {schema['exclusiveMinimum']}")
            if "exclusiveMaximum" in schema and instance >= schema["exclusiveMaximum"]:
                errors.append(f"{path}: {instance} >= exclusiveMaximum {schema['exclusiveMaximum']}")
            if "multipleOf" in schema:
                divisor = schema["multipleOf"]
                if (
                    isinstance(divisor, bool)
                    or not isinstance(divisor, (int, float))
                    or not math.isfinite(divisor)
                    or divisor <= 0
                ):
                    errors.append(f"{path}: invalid multipleOf {divisor!r}")
                elif not math.isfinite(instance):
                    errors.append(f"{path}: {instance} is not a multipleOf {divisor}")
                else:
                    if isinstance(instance, int) and isinstance(divisor, int):
                        is_multiple = (instance % divisor) == 0
                    else:
                        is_multiple = (Decimal(str(instance)) % Decimal(str(divisor))) == 0
                    if not is_multiple:
                        errors.append(f"{path}: {instance} is not a multipleOf {divisor}")

        if isinstance(instance, list):
            if "minItems" in schema and len(instance) < schema["minItems"]:
                errors.append(f"{path}: len {len(instance)} < minItems {schema['minItems']}")
            if "maxItems" in schema and len(instance) > schema["maxItems"]:
                errors.append(f"{path}: len {len(instance)} > maxItems {schema['maxItems']}")
            if "items" in schema and isinstance(schema["items"], dict):
                for idx, item in enumerate(instance):
                    errors.extend(self._validate_node(schema["items"], item, f"{path}[{idx}]", active_refs))

        if isinstance(instance, dict):
            props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
            pat_props = schema.get("patternProperties") if isinstance(schema.get("patternProperties"), dict) else {}
            for req in schema.get("required", []):
                if req not in instance:
                    errors.append(f"{path}: missing required property {req!r}")
            for k, v in instance.items():
                matched = False
                child_path = f"{path}.{k}"
                if k in props and isinstance(props[k], dict):
                    matched = True
                    errors.extend(self._validate_node(props[k], v, child_path, active_refs))
                for pat, sub in pat_props.items():
                    if re.search(pat, k) is not None and isinstance(sub, dict):
                        matched = True
                        errors.extend(self._validate_node(sub, v, child_path, active_refs))
                if not matched:
                    addl = schema.get("additionalProperties", True)
                    if addl is False:
                        errors.append(f"{path}: additional property {k!r} not allowed")
                    elif isinstance(addl, dict):
                        errors.extend(self._validate_node(addl, v, child_path, active_refs))

        if "allOf" in schema:
            for sub in schema["allOf"]:
                errors.extend(self._validate_node(sub, instance, path, active_refs))

        if "anyOf" in schema:
            if not any(not self._validate_node(sub, instance, path, active_refs) for sub in schema["anyOf"]):
                errors.append(f"{path}: failed all anyOf branches")

        if "oneOf" in schema:
            matches = sum(1 for sub in schema["oneOf"] if not self._validate_node(sub, instance, path, active_refs))
            if matches != 1:
                errors.append(f"{path}: expected exactly 1 oneOf branch match, got {matches}")

        return errors


def inspect_schema_structure(name: str, path: pathlib.Path, errors: list[str]) -> dict[str, Any] | None:
    if not path.is_file():
        errors.append(f"schemas/{name}.schema.json: missing file")
        return None

    mode = stat.S_IMODE(path.stat().st_mode)
    if mode != 0o644:
        errors.append(f"schemas/{name}.schema.json: mode {oct(mode)}, expected 0o644")

    raw = path.read_text(encoding="utf-8")
    if TYPEBOX_INTERNAL_RE.search(raw):
        errors.append(f"schemas/{name}.schema.json: contains forbidden TypeBox internal keyword (~*)")

    try:
        doc = json.loads(raw)
    except ValueError as exc:
        errors.append(f"schemas/{name}.schema.json: invalid JSON ({exc})")
        return None

    if not isinstance(doc, dict):
        errors.append(f"schemas/{name}.schema.json: root must be a JSON object")
        return None

    if doc.get("$schema") != SCHEMA_DIALECT:
        errors.append(f"schemas/{name}.schema.json: invalid $schema {doc.get('$schema')!r}")
    expected_id = f"{SCHEMA_ID_BASE}{name}.schema.json"
    if doc.get("$id") != expected_id:
        errors.append(f"schemas/{name}.schema.json: invalid $id {doc.get('$id')!r}, expected {expected_id!r}")
    comment = doc.get("$comment")
    if not isinstance(comment, str) or not comment.strip():
        errors.append(f"schemas/{name}.schema.json: missing or empty $comment")

    defs = doc.get("$defs")
    if not isinstance(defs, dict) or not defs:
        errors.append(f"schemas/{name}.schema.json: missing or empty $defs")
        return doc

    refs: list[str] = []

    def walk_schema(node: Any, loc: str) -> None:
        if not isinstance(node, dict):
            return
        for k, v in node.items():
            if k not in SUPPORTED_SCHEMA_KEYWORDS:
                errors.append(f"schemas/{name}.schema.json: unsupported keyword {k!r} at {loc}")
            if k == "$ref":
                if isinstance(v, str):
                    refs.append(v)
                else:
                    errors.append(f"schemas/{name}.schema.json: non-string $ref at {loc}")
            elif k in ("properties", "patternProperties", "$defs") and isinstance(v, dict):
                for ck, cv in v.items():
                    walk_schema(cv, f"{loc}.{k}.{ck}")
            elif k in ("items", "additionalProperties") and isinstance(v, dict):
                walk_schema(v, f"{loc}.{k}")
            elif k in ("anyOf", "oneOf", "allOf") and isinstance(v, list):
                for idx, branch in enumerate(v):
                    walk_schema(branch, f"{loc}.{k}[{idx}]")

    walk_schema(doc, "$")

    prefix = "#/$defs/"
    used: set[str] = set()
    for ref in refs:
        if not ref.startswith(prefix):
            errors.append(f"schemas/{name}.schema.json: $ref {ref!r} escapes {prefix}")
            continue
        def_name = ref[len(prefix):]
        if "/" in def_name or def_name not in defs:
            errors.append(f"schemas/{name}.schema.json: dangling $ref {ref!r}")
            continue
        used.add(def_name)

    unused = sorted(set(defs.keys()) - used)
    for def_name in unused:
        errors.append(f"schemas/{name}.schema.json: unused $defs entry {def_name!r}")

    # Detect static $ref cycles among $defs entries.
    def collect_direct_refs(node: Any, acc: set[str]) -> None:
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith(prefix):
                acc.add(ref[len(prefix):])
            for k, v in node.items():
                if k in ("properties", "patternProperties", "$defs") and isinstance(v, dict):
                    for cv in v.values():
                        collect_direct_refs(cv, acc)
                elif k in ("items", "additionalProperties") and isinstance(v, dict):
                    collect_direct_refs(v, acc)
                elif k in ("anyOf", "oneOf", "allOf") and isinstance(v, list):
                    for branch in v:
                        collect_direct_refs(branch, acc)

    graph: dict[str, set[str]] = {}
    for def_name, def_schema in defs.items():
        deps: set[str] = set()
        collect_direct_refs(def_schema, deps)
        graph[def_name] = deps

    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> None:
        if node in visited:
            return
        if node in visiting:
            errors.append(f"schemas/{name}.schema.json: static $ref cycle involving $defs.{node}")
            return
        visiting.add(node)
        for nxt in sorted(graph.get(node, ())):
            if nxt in graph:
                dfs(nxt)
        visiting.remove(node)
        visited.add(node)

    for def_name in sorted(graph.keys()):
        dfs(def_name)

    return doc


def config_fixtures() -> list[tuple[str, str, bool, Any]]:
    """Mirror upstream config-schemas.test.ts fixtures adapted to BloodyPi schemas."""
    return [
        # models.json
        (
            "models",
            "valid-provider-and-all-model-types",
            True,
            {
                "$schema": f"{SCHEMA_ID_BASE}models.schema.json",
                "providers": {
                    "local": {
                        "api": "openai-completions",
                        "baseUrl": "http://localhost:1234/v1",
                        "apiKey": "${LOCAL_KEY}",
                        "headers": {"X-Test": "1"},
                        "models": [
                            {
                                "id": "chat-1",
                                "name": "Chat 1",
                                "type": "chat",
                                "reasoning": True,
                                "input": ["text", "image"],
                                "contextWindow": 128000,
                                "maxTokens": 8192,
                                "cost": {"input": 1.5, "output": 3.0, "cacheRead": 0.2, "cacheWrite": 0.5},
                            },
                            {"id": "img-1", "type": "image", "api": "openrouter-images", "output": ["image", "text"], "outputText": True},
                            {"id": "cls-1", "type": "classifier", "api": "openai-decisions"},
                        ],
                    }
                },
                "virtualModels": [
                    {"name": "fast", "candidates": ["local/chat-1:low", {"provider": "local", "id": "chat-1", "thinking": "high"}]}
                ],
            },
        ),
        ("models", "valid-virtual-models-map", True, {"virtualModels": {"default": ["local/chat-1"], "alt": {"targets": ["local/chat-1"], "description": "Alias"}}}),
        ("models", "invalid-empty-model-id", False, {"providers": {"local": {"models": [{"id": ""}]}}}),
        ("models", "invalid-unknown-api", False, {"providers": {"local": {"api": "bogus"}}}),
        ("models", "invalid-negative-cost", False, {"providers": {"local": {"models": [{"id": "m", "cost": {"input": -1}}]}}}),
        ("models", "invalid-input-modality", False, {"providers": {"local": {"models": [{"id": "m", "input": ["audio"]}]}}}),
        ("models", "invalid-empty-provider-key", False, {"providers": {"": {"baseUrl": "http://localhost:1234/v1"}}}),
        ("models", "invalid-empty-virtual-candidate", False, {"virtualModels": {"bad": [""]}}),
        # settings.json
        (
            "settings",
            "valid-full-settings",
            True,
            {
                "$schema": f"{SCHEMA_ID_BASE}settings.schema.json",
                "defaultProvider": "openai",
                "defaultModel": "gpt-5",
                "defaultThinkingLevel": "high",
                "enabledModels": ["openai/*"],
                "defaultTools": ["+read", "-write"],
                "transport": "websocket",
                "theme": "dark",
                "hideThinkingBlock": True,
                "quietStartup": True,
                "collapseChangelog": True,
                "showImages": False,
                "blockImages": True,
                "tuiMode": "regular",
                "treeFilterMode": "no-tools",
                "editorPaddingX": 4,
                "autocompleteMaxVisible": 12,
                "steeringMode": "all",
                "followUpMode": "one-at-a-time",
                "doubleEscapeAction": "fork",
                "defaultProjectTrust": "trust",
                "enableSkillCommands": False,
                "autoCompact": True,
                "shellPath": "/bin/bash",
                "shellCommandPrefix": "set -e;",
                "externalEditor": "nvim",
                "sessionDir": "/tmp/sessions",
                "packages": ["https://example.test/pkg.git"],
                "terminal": {"showImages": True},
                "images": {"blockImages": False},
                "compaction": {"enabled": True, "reserveTokens": 16384, "keepRecentTokens": 20000},
                "codemode": {"mode": "only", "inlineBudget": 4096},
                "bloodmode": {"mode": "on", "inline_budget": 1024},
                "retry": {"enabled": True, "maxRetries": 3, "baseDelayMs": 500, "maxDelayMs": 10000},
            },
        ),
        ("settings", "invalid-thinking-level", False, {"defaultThinkingLevel": "extreme"}),
        ("settings", "invalid-quiet-startup-type", False, {"quietStartup": "header"}),
        ("settings", "invalid-retry-max", False, {"retry": {"maxRetries": 99}}),
        ("settings", "invalid-autocomplete-min", False, {"autocompleteMaxVisible": 0}),
        ("settings", "invalid-codemode-mode", False, {"codemode": {"mode": "always"}}),
        ("settings", "invalid-unknown-setting", False, {"notASetting": True}),
        ("settings", "invalid-bool-for-int", False, {"editorPaddingX": True}),
        # keybindings.json
        (
            "keybindings",
            "valid-bindings",
            True,
            {
                "$schema": f"{SCHEMA_ID_BASE}keybindings.schema.json",
                "submit": "enter",
                "newline": ["shift+enter", "ctrl+j"],
                "app.interrupt": [],
                "tui.editor.scrollUp": "ctrl+u",
                "cycleModelForward": "ctrl+n",
            },
        ),
        ("keybindings", "invalid-number-binding", False, {"submit": 42}),
        ("keybindings", "invalid-empty-binding", False, {"submit": ""}),
        ("keybindings", "invalid-empty-list-item", False, {"submit": ["enter", ""]}),
        ("keybindings", "invalid-unknown-action", False, {"notAnAction": "enter"}),
        # mcp.json
        (
            "mcp",
            "valid-stdio-and-http",
            True,
            {
                "$schema": f"{SCHEMA_ID_BASE}mcp.schema.json",
                "mcpServers": {
                    "filesystem": {
                        "command": "npx",
                        "args": ["-y", "server"],
                        "env": {"KEY": "${KEY}"},
                        "cwd": "./tools",
                        "exposure": "codemode-deferred",
                        "toolExposure": {"search": "direct", "delete_*": "hidden"},
                        "timeoutMs": 30000,
                        "description": "Local tools",
                        "instructions": "Read-only preferred",
                        "aliases": ["files"],
                        "enabled": False,
                    },
                    "docs": {
                        "url": "https://example.test/mcp",
                        "headers": {"Authorization": "Bearer ${DOCS_TOKEN}"},
                        "auth": "provider-id",
                    },
                },
            },
        ),
        ("mcp", "invalid-missing-mcpServers", False, {}),
        ("mcp", "invalid-missing-transport", False, {"mcpServers": {"x": {"enabled": True}}}),
        ("mcp", "invalid-both-transports", False, {"mcpServers": {"both": {"command": "srv", "url": "https://example.test/mcp"}}}),
        ("mcp", "invalid-ftp-url", False, {"mcpServers": {"bad": {"url": "ftp://example.test/mcp"}}}),
        ("mcp", "invalid-command-type", False, {"mcpServers": {"bad": {"command": 42}}}),
        ("mcp", "invalid-exposure", False, {"mcpServers": {"bad": {"command": "srv", "exposure": "codemod"}}}),
        ("mcp", "invalid-timeout-zero", False, {"mcpServers": {"bad": {"command": "srv", "timeoutMs": 0}}}),
        ("mcp", "invalid-empty-server-name", False, {"mcpServers": {"": {"command": "srv"}}}),
        # theme.json
        (
            "theme",
            "valid-theme",
            True,
            {
                "$schema": f"{SCHEMA_ID_BASE}theme.schema.json",
                "name": "custom",
                "appearance": "dark",
                "vars": {"primary": "#112233", "soft": "okhsl(210, 0.4, 0.5)"},
                "colors": {"accent": "primary", "text": "", "scrollbarTrack": "#445566"},
                "export": {"pageBg": "#000000", "cardBg": "primary", "infoBg": "soft"},
            },
        ),
        ("theme", "invalid-appearance", False, {"appearance": "blue"}),
        ("theme", "invalid-color-type", False, {"colors": {"accent": 7}}),
        ("theme", "invalid-var-type", False, {"vars": {"primary": 42}}),
    ]


def run_oracle_1(root: pathlib.Path, bin_path: pathlib.Path) -> tuple[bool, str, list[str]]:
    errors: list[str] = []
    schemas_dir = root / "packages/coding-agent/schemas"
    validators: dict[str, Draft202012Validator] = {}

    for name in SCHEMAS:
        doc = inspect_schema_structure(name, schemas_dir / f"{name}.schema.json", errors)
        if doc is not None:
            validators[name] = Draft202012Validator(doc)

    # Probe binary schema subcommand capabilities.
    help_proc = subprocess.run([str(bin_path), "schemas", "--help"], capture_output=True, text=True, timeout=15)
    help_out = (help_proc.stdout or "") + (help_proc.stderr or "")
    has_validate = "validate" in help_out
    if not has_validate:
        errors.append(f"{bin_path} does not support 'schemas validate' (rebuild ./bloodypi or pass --bin)")

    check_proc = subprocess.run([str(bin_path), "schemas", "check"], capture_output=True, text=True, cwd=root, timeout=15)
    if check_proc.returncode != 0:
        errors.append(f"schemas check failed (rc={check_proc.returncode}): {(check_proc.stderr or check_proc.stdout).strip()}")

    fixtures = config_fixtures()
    agreed = 0
    with tempfile.TemporaryDirectory(prefix="w4-oracle1-") as tmp:
        tmp_dir = pathlib.Path(tmp)
        for kind, label, expected_valid, payload in fixtures:
            val = validators.get(kind)
            if val is None:
                continue
            py_errs = val.validate(payload)
            py_valid = len(py_errs) == 0
            if py_valid != expected_valid:
                errors.append(f"oracle1 {kind}/{label}: python validator got valid={py_valid}, expected {expected_valid} (errs={py_errs})")

            if has_validate:
                fpath = tmp_dir / f"{kind}-{label}.json"
                fpath.write_text(json.dumps(payload), encoding="utf-8")
                bp = subprocess.run([str(bin_path), "schemas", "validate", kind, str(fpath)], capture_output=True, text=True, timeout=15)
                if bp.returncode not in (0, 1):
                    errors.append(f"oracle1 {kind}/{label}: binary exited unexpected rc={bp.returncode}: {bp.stderr.strip()}")
                    continue
                bin_valid = bp.returncode == 0
                if bin_valid != py_valid:
                    errors.append(
                        f"oracle1 {kind}/{label}: disagreement py_valid={py_valid} vs bin_valid={bin_valid} "
                        f"(py={py_errs[:2]}, bin={(bp.stderr or bp.stdout).strip()!r})"
                    )
                else:
                    agreed += 1

    detail = f"{len(validators)}/5 schemas, {agreed}/{len(fixtures)} fixture agreements, schemas check rc={check_proc.returncode}"
    return len(errors) == 0, detail, errors


def read_line_timeout(pipe: Any, timeout_s: float) -> str:
    sel = selectors.DefaultSelector()
    try:
        sel.register(pipe, selectors.EVENT_READ)
        deadline = time.monotonic() + timeout_s
        while True:
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise TimeoutError(f"timed out after {timeout_s}s waiting for RPC response line")
            events = sel.select(rem)
            if events:
                line = pipe.readline()
                return line
    finally:
        sel.close()


def run_rpc_session(cmd: list[str], extra_env: dict[str, str]) -> tuple[dict[str, dict[str, Any]], int, str, list[str]]:
    errors: list[str] = []
    responses: dict[str, dict[str, Any]] = {}
    reqs = [
        {"id": "1", "type": "get_state"},
        {"id": "2", "type": "get_commands"},
        {"id": "3", "type": "new_session"},
    ]
    with tempfile.TemporaryDirectory(prefix="w4-rpc-") as tmp:
        home = os.path.join(tmp, "home")
        agent = os.path.join(tmp, "agent")
        cwd = os.path.join(tmp, "cwd")
        os.makedirs(home)
        os.makedirs(agent)
        os.makedirs(cwd)
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": home,
            "PI_CODING_AGENT_DIR": agent,
            "BLOODYPI_AGENT_DIR": agent,
            "TERM": "dumb",
            "NO_COLOR": "1",
        }
        env.update(extra_env)

        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            cwd=cwd,
            env=env,
        )
        try:
            assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
            for req in reqs:
                proc.stdin.write(json.dumps(req) + "\n")
                proc.stdin.flush()
                raw_line = read_line_timeout(proc.stdout, 20.0)
                if not raw_line:
                    errors.append(f"{cmd[0]}: unexpected EOF on {req['type']}")
                    break
                try:
                    obj = json.loads(raw_line)
                except ValueError as exc:
                    errors.append(f"{cmd[0]}: invalid JSON on {req['type']}: {exc} ({raw_line[:160]!r})")
                    break
                if not isinstance(obj, dict):
                    errors.append(f"{cmd[0]}: non-object response on {req['type']}")
                    break
                responses[req["type"]] = obj
            proc.stdin.close()
            rc = proc.wait(timeout=15)
            stderr = proc.stderr.read()
        except Exception as exc:
            proc.kill()
            proc.wait(timeout=5)
            return responses, -1, "", errors + [f"{cmd[0]}: {exc}"]
    return responses, rc, stderr, errors


def check_rpc_invariants(label: str, responses: dict[str, dict[str, Any]], rc: int) -> list[str]:
    errors: list[str] = []
    if rc != 0:
        errors.append(f"{label}: expected clean EOF exit 0, got rc={rc}")

    expected_ids = {"get_state": "1", "get_commands": "2", "new_session": "3"}
    for cmd_name, req_id in expected_ids.items():
        resp = responses.get(cmd_name)
        if resp is None:
            errors.append(f"{label}: missing response for {cmd_name}")
            continue
        if resp.get("id") != req_id:
            errors.append(f"{label}/{cmd_name}: id {resp.get('id')!r} != {req_id!r}")
        if resp.get("type") != "response":
            errors.append(f"{label}/{cmd_name}: type {resp.get('type')!r} != 'response'")
        if resp.get("command") != cmd_name:
            errors.append(f"{label}/{cmd_name}: command {resp.get('command')!r} != {cmd_name!r}")
        if resp.get("success") is not True:
            errors.append(f"{label}/{cmd_name}: success != true ({resp!r})")
        if not isinstance(resp.get("data"), dict):
            errors.append(f"{label}/{cmd_name}: data must be object")

    st = responses.get("get_state", {}).get("data")
    if isinstance(st, dict):
        model = st.get("model")
        if not isinstance(model, dict):
            errors.append(f"{label}/get_state: data.model must be object")
        else:
            for k, typ in (
                ("id", str),
                ("name", str),
                ("api", str),
                ("provider", str),
                ("baseUrl", str),
                ("reasoning", bool),
                ("contextWindow", int),
                ("maxTokens", int),
            ):
                if k not in model or type(model[k]) is not typ:
                    errors.append(f"{label}/get_state: data.model.{k} missing or wrong type (got {model.get(k)!r})")
        for k, typ in (
            ("thinkingLevel", str),
            ("isStreaming", bool),
            ("isCompacting", bool),
            ("steeringMode", str),
            ("followUpMode", str),
            ("sessionFile", str),
            ("sessionId", str),
            ("autoCompactionEnabled", bool),
            ("messageCount", int),
            ("pendingMessageCount", int),
        ):
            if k not in st or type(st[k]) is not typ:
                errors.append(f"{label}/get_state: data.{k} missing or wrong type (got {st.get(k)!r})")
        if isinstance(st.get("sessionFile"), str) and not st["sessionFile"].endswith(".jsonl"):
            errors.append(f"{label}/get_state: sessionFile does not end with .jsonl: {st['sessionFile']!r}")
        if isinstance(st.get("sessionId"), str) and not st["sessionId"]:
            errors.append(f"{label}/get_state: empty sessionId")
        if st.get("messageCount") != 0 or st.get("pendingMessageCount") != 0:
            errors.append(f"{label}/get_state: expected zero message counts on fresh session")

    cmds = responses.get("get_commands", {}).get("data")
    if isinstance(cmds, dict):
        items = cmds.get("commands")
        if not isinstance(items, list):
            errors.append(f"{label}/get_commands: data.commands must be array")
        else:
            for idx, item in enumerate(items):
                if not isinstance(item, dict):
                    errors.append(f"{label}/get_commands: commands[{idx}] must be object")
                    continue
                for k in ("name", "description", "source"):
                    if not isinstance(item.get(k), str):
                        errors.append(f"{label}/get_commands: commands[{idx}].{k} must be string")

    ns = responses.get("new_session", {}).get("data")
    if isinstance(ns, dict):
        if ns.get("cancelled") is not False:
            errors.append(f"{label}/new_session: expected cancelled=false, got {ns.get('cancelled')!r}")

    return errors


def rewrite_session_cwd(src: pathlib.Path, dst: pathlib.Path, new_cwd: pathlib.Path) -> None:
    lines = src.read_text(encoding="utf-8").splitlines(keepends=True)
    if lines:
        hdr = json.loads(lines[0])
        if isinstance(hdr, dict):
            hdr["cwd"] = str(new_cwd)
            lines[0] = json.dumps(hdr) + "\n"
    dst.write_text("".join(lines), encoding="utf-8")


def run_rpc_commands(
    cmd: list[str],
    reqs: list[dict[str, Any]],
    cwd: pathlib.Path,
    env: dict[str, str],
) -> tuple[list[dict[str, Any]], int, str, list[str]]:
    errors: list[str] = []
    responses: list[dict[str, Any]] = []
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        cwd=cwd,
        env=env,
    )
    try:
        assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
        for req in reqs:
            proc.stdin.write(json.dumps(req) + "\n")
            proc.stdin.flush()
            raw_line = read_line_timeout(proc.stdout, 30.0)
            if not raw_line:
                errors.append(f"{cmd[0]}: unexpected EOF on {req['type']}")
                break
            try:
                obj = json.loads(raw_line)
            except ValueError as exc:
                errors.append(f"{cmd[0]}: invalid JSON on {req['type']}: {exc}")
                break
            if not isinstance(obj, dict):
                errors.append(f"{cmd[0]}: non-object response on {req['type']}")
                break
            responses.append(obj)
        proc.stdin.close()
        rc = proc.wait(timeout=20)
        stderr = proc.stderr.read()
    except Exception as exc:
        proc.kill()
        proc.wait(timeout=5)
        return responses, -1, "", errors + [f"{cmd[0]}: {exc}"]
    return responses, rc, stderr, errors


def run_shared_fixture_differential(
    root: pathlib.Path,
    bin_path: pathlib.Path,
    pi_bin: pathlib.Path,
    pi_env: dict[str, str],
) -> tuple[int, list[str]]:
    errors: list[str] = []
    fixtures_dir = root / "packages/coding-agent/scripts/test/fixtures"
    checks_done = 0

    def isolated_env(tmp_dir: pathlib.Path, extra: dict[str, str]) -> tuple[dict[str, str], pathlib.Path]:
        home = tmp_dir / "home"
        agent = tmp_dir / "agent"
        cwd = tmp_dir / "cwd"
        home.mkdir(exist_ok=True)
        agent.mkdir(exist_ok=True)
        cwd.mkdir(exist_ok=True)
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(home),
            "PI_CODING_AGENT_DIR": str(agent),
            "BLOODYPI_AGENT_DIR": str(agent),
            "TERM": "dumb",
            "NO_COLOR": "1",
        }
        env.update(extra)
        return env, cwd

    # Session fixtures: RPC get_state/get_messages + --export HTML smoke.
    for fix_name, exact_counts in (("before-compaction.jsonl", False), ("large-session.jsonl", True)):
        src = fixtures_dir / fix_name
        if not src.is_file():
            errors.append(f"fixture missing: {src}")
            continue
        results: dict[str, dict[str, Any]] = {}
        for label, exe, extra in (("bloodypi", bin_path, {}), ("pi", pi_bin, pi_env)):
            with tempfile.TemporaryDirectory(prefix=f"w5-fix-{label}-") as td:
                tdir = pathlib.Path(td)
                env, cwd = isolated_env(tdir, extra)
                copy = tdir / fix_name
                rewrite_session_cwd(src, copy, cwd)
                reqs = [{"id": "1", "type": "get_state"}, {"id": "2", "type": "get_messages"}]
                resps, rc, _, rerrs = run_rpc_commands(
                    [str(exe), "--mode", "rpc", "--session", str(copy)], reqs, cwd, env
                )
                errors.extend(f"{fix_name}/{label}: {e}" for e in rerrs)
                if rc != 0:
                    errors.append(f"{fix_name}/{label}: RPC exited rc={rc}")
                if len(resps) == 2 and resps[0].get("success") is True and resps[1].get("success") is True:
                    st = resps[0].get("data") or {}
                    msgs = (resps[1].get("data") or {}).get("messages")
                    if not isinstance(msgs, list):
                        errors.append(f"{fix_name}/{label}: get_messages.data.messages not a list")
                    else:
                        if st.get("messageCount") != len(msgs):
                            errors.append(
                                f"{fix_name}/{label}: messageCount={st.get('messageCount')} != len(messages)={len(msgs)}"
                            )
                        results[label] = {
                            "sessionId": st.get("sessionId"),
                            "messageCount": st.get("messageCount"),
                            "roles": [m.get("role") for m in msgs[:5] if isinstance(m, dict)],
                        }
                else:
                    errors.append(f"{fix_name}/{label}: incomplete or failed RPC responses")

                out_html = tdir / "export.html"
                ep = subprocess.run(
                    [str(exe), "--export", str(copy), str(out_html)],
                    cwd=cwd,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                if ep.returncode != 0 or not out_html.is_file():
                    errors.append(f"{fix_name}/{label}: --export failed (rc={ep.returncode})")
                else:
                    head = out_html.read_text(encoding="utf-8", errors="replace")[:512].lower()
                    if "<!doctype html>" not in head or "<html" not in head:
                        errors.append(f"{fix_name}/{label}: --export output is not valid HTML")

        if "bloodypi" in results and "pi" in results:
            b, p = results["bloodypi"], results["pi"]
            if b["sessionId"] != p["sessionId"]:
                errors.append(f"{fix_name}: sessionId mismatch bloodypi={b['sessionId']!r} vs pi={p['sessionId']!r}")
            if not (isinstance(b["messageCount"], int) and b["messageCount"] > 0):
                errors.append(f"{fix_name}: bloodypi messageCount must be > 0, got {b['messageCount']!r}")
            if exact_counts:
                if b["messageCount"] != p["messageCount"]:
                    errors.append(
                        f"{fix_name}: messageCount mismatch bloodypi={b['messageCount']} vs pi={p['messageCount']}"
                    )
                if b["roles"] != p["roles"]:
                    errors.append(f"{fix_name}: leading roles mismatch bloodypi={b['roles']} vs pi={p['roles']}")
        checks_done += 1

    # Skills fixtures: discovery & collision deduplication via --skill + get_commands.
    for sdir_name in ("skills", "skills-collision"):
        src_dir = fixtures_dir / sdir_name
        if not src_dir.is_dir():
            errors.append(f"fixture directory missing: {src_dir}")
            continue
        skill_sets: dict[str, list[str]] = {}
        for label, exe, extra in (("bloodypi", bin_path, {}), ("pi", pi_bin, pi_env)):
            with tempfile.TemporaryDirectory(prefix=f"w5-skills-{label}-") as td:
                tdir = pathlib.Path(td)
                env, cwd = isolated_env(tdir, extra)
                dst_dir = tdir / sdir_name
                shutil.copytree(src_dir, dst_dir)
                resps, rc, _, rerrs = run_rpc_commands(
                    [str(exe), "--mode", "rpc", "--skill", str(dst_dir)],
                    [{"id": "1", "type": "get_commands"}],
                    cwd,
                    env,
                )
                errors.extend(f"{sdir_name}/{label}: {e}" for e in rerrs)
                if rc != 0 or not resps or resps[0].get("success") is not True:
                    errors.append(f"{sdir_name}/{label}: get_commands failed (rc={rc})")
                    continue
                cmds = (resps[0].get("data") or {}).get("commands", [])
                skill_sets[label] = sorted(
                    c["name"]
                    for c in cmds
                    if isinstance(c, dict)
                    and isinstance(c.get("name"), str)
                    and (c.get("source") == "skill" or c["name"].startswith("skill:"))
                )
        if "bloodypi" in skill_sets and "pi" in skill_sets:
            if skill_sets["bloodypi"] != skill_sets["pi"]:
                errors.append(
                    f"{sdir_name}: skill command mismatch bloodypi={skill_sets['bloodypi']} vs pi={skill_sets['pi']}"
                )
        checks_done += 1

    return checks_done, errors


def run_oracle_2(root: pathlib.Path, bin_path: pathlib.Path, pi_bin: pathlib.Path) -> tuple[bool, str, list[str]]:
    if not (pi_bin.is_file() and os.access(pi_bin, os.X_OK)):
        return True, f"skipped ({pi_bin} not installed)", []

    errors: list[str] = []
    b_res, b_rc, _, b_errs = run_rpc_session([str(bin_path), "--mode", "rpc"], {})
    errors.extend(b_errs)
    errors.extend(check_rpc_invariants("bloodypi", b_res, b_rc))

    # Pass BUN_INSTALL solely so the pi launcher script locates the bun executable;
    # HOME, PI_CODING_AGENT_DIR, and BLOODYPI_AGENT_DIR remain isolated tempdirs.
    real_bun_install = os.environ.get("BUN_INSTALL") or os.path.join(os.path.expanduser("~"), ".bun")
    pi_env = {"BUN_INSTALL": real_bun_install} if os.path.isdir(real_bun_install) else {}
    p_res, p_rc, _, p_errs = run_rpc_session([str(pi_bin), "--mode", "rpc"], pi_env)
    errors.extend(p_errs)
    errors.extend(check_rpc_invariants("pi", p_res, p_rc))

    # Compare shared normalized envelope and state keys across both implementations.
    b_cmds = len(b_res.get("get_commands", {}).get("data", {}).get("commands", []))
    p_cmds = len(p_res.get("get_commands", {}).get("data", {}).get("commands", []))
    if not errors:
        b_state = b_res["get_state"]["data"]
        p_state = p_res["get_state"]["data"]
        for k in ("thinkingLevel", "isStreaming", "isCompacting", "steeringMode", "followUpMode", "autoCompactionEnabled", "messageCount", "pendingMessageCount"):
            if b_state[k] != p_state[k]:
                errors.append(f"differential mismatch on get_state.{k}: bloodypi={b_state[k]!r} vs pi={p_state[k]!r}")

    fix_count, fix_errs = run_shared_fixture_differential(root, bin_path, pi_bin, pi_env)
    errors.extend(fix_errs)

    detail = f"bloodypi rc={b_rc} ({b_cmds} cmds) vs pi rc={p_rc} ({p_cmds} cmds), {fix_count} shared fixture suites"
    return len(errors) == 0, detail, errors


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


def validate_docs_catalog(root: pathlib.Path, errors: list[str]) -> int:
    docs_dir = root / "docs"
    catalog_path = docs_dir / "docs.json"
    if not catalog_path.is_file():
        errors.append("missing docs/docs.json navigation catalog")
        return 0
    try:
        doc = json.loads(catalog_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        errors.append(f"docs/docs.json: invalid JSON ({exc})")
        return 0
    if not isinstance(doc, dict):
        errors.append("docs/docs.json: root must be a JSON object")
        return 0
    nav = doc.get("navigation")
    if not isinstance(nav, list) or not nav:
        errors.append("docs/docs.json: navigation must be a non-empty array")
        return 0

    nav_paths: list[str] = []
    seen_paths: set[str] = set()
    seen_sections: set[str] = set()

    def walk_items(items: Any, loc: str) -> None:
        if not isinstance(items, list) or not items:
            errors.append(f"docs/docs.json: {loc} must be a non-empty array")
            return
        for idx, item in enumerate(items):
            iloc = f"{loc}[{idx}]"
            if not isinstance(item, dict):
                errors.append(f"docs/docs.json: {iloc} must be an object")
                continue
            title = item.get("title")
            if not isinstance(title, str) or not title.strip():
                errors.append(f"docs/docs.json: {iloc}.title must be a non-empty string")
            has_path = "path" in item
            has_items = "items" in item
            if has_path == has_items:
                errors.append(f"docs/docs.json: {iloc} must define exactly one of 'path' or 'items'")
                continue
            if has_path:
                p = item["path"]
                if not isinstance(p, str) or not p.endswith(".md") or p.startswith("/") or ".." in pathlib.PurePosixPath(p).parts:
                    errors.append(f"docs/docs.json: {iloc}.path invalid: {p!r}")
                    continue
                if p in seen_paths:
                    errors.append(f"docs/docs.json: duplicate navigation target {p!r}")
                else:
                    seen_paths.add(p)
                    nav_paths.append(p)
                if not (docs_dir / p).is_file():
                    errors.append(f"docs/docs.json: missing target docs/{p}")
            else:
                walk_items(item["items"], f"{iloc}.items")

    for sidx, section in enumerate(nav):
        sloc = f"navigation[{sidx}]"
        if not isinstance(section, dict):
            errors.append(f"docs/docs.json: {sloc} must be an object")
            continue
        stitle = section.get("title")
        if not isinstance(stitle, str) or not stitle.strip():
            errors.append(f"docs/docs.json: {sloc}.title must be a non-empty string")
        else:
            norm_sec = stitle.strip().lower()
            if norm_sec in seen_sections:
                errors.append(f"docs/docs.json: duplicate root section {stitle!r}")
            seen_sections.add(norm_sec)
        walk_items(section.get("items"), f"{sloc}.items")

    actual_md = sorted(p.relative_to(docs_dir).as_posix() for p in docs_dir.rglob("*.md") if p.is_file())
    actual_set = set(actual_md)
    for orphan in sorted(actual_set - seen_paths):
        errors.append(f"docs/docs.json: orphaned doc page not listed in navigation: docs/{orphan}")

    # Slug collision check across all docs pages (case-insensitive stem).
    slug_to_path: dict[str, str] = {}
    for rel in actual_md:
        slug = pathlib.PurePosixPath(rel).with_suffix("").as_posix().lower()
        if slug in slug_to_path:
            errors.append(f"docs/docs.json: slug collision between docs/{slug_to_path[slug]} and docs/{rel}")
        else:
            slug_to_path[slug] = rel

    redirects = doc.get("redirects", [])
    if not isinstance(redirects, list):
        errors.append("docs/docs.json: redirects must be an array")
    else:
        seen_from: set[str] = set()
        for ridx, redir in enumerate(redirects):
            if not isinstance(redir, dict):
                errors.append(f"docs/docs.json: redirects[{ridx}] must be an object")
                continue
            rfrom = redir.get("from")
            rto = redir.get("to")
            if not isinstance(rfrom, str) or not rfrom.endswith(".md") or not isinstance(rto, str) or not rto.endswith(".md"):
                errors.append(f"docs/docs.json: redirects[{ridx}] requires .md 'from' and 'to'")
                continue
            rfrom_slug = pathlib.PurePosixPath(rfrom).with_suffix("").as_posix().lower()
            if rfrom_slug in seen_from:
                errors.append(f"docs/docs.json: duplicate redirect source {rfrom!r}")
            seen_from.add(rfrom_slug)
            if rfrom_slug in slug_to_path:
                errors.append(f"docs/docs.json: redirect source {rfrom!r} collides with existing page docs/{slug_to_path[rfrom_slug]}")
            if not (docs_dir / rto).is_file():
                errors.append(f"docs/docs.json: redirect target missing: docs/{rto}")

    return len(nav_paths)


def run_oracle_3(root: pathlib.Path, bin_path: pathlib.Path) -> tuple[bool, str, list[str]]:
    errors: list[str] = []
    catalog_pages = validate_docs_catalog(root, errors)
    docs = [root / "packages/coding-agent/README.md"] + sorted((root / "docs").glob("*.md"))
    md_links_checked = 0
    pkg_cites_checked = 0

    for doc in docs:
        if not doc.is_file():
            continue
        raw = doc.read_text(encoding="utf-8")
        prose = strip_fenced_code(raw)
        rel_doc = doc.relative_to(root)

        for mo in MD_LINK_RE.finditer(prose):
            href = mo.group(1).strip()
            if not href or SCHEME_RE.match(href) or href.startswith("//") or href.startswith("/"):
                continue
            if not href.endswith(".md"):
                continue
            md_links_checked += 1
            target = (doc.parent / href).resolve()
            if not target.is_file():
                errors.append(f"{rel_doc}: broken relative markdown link -> {href}")

        for mo in PKG_CITE_RE.finditer(WEB_URL_RE.sub("", raw)):
            cite = mo.group(0)
            if any(c in cite for c in "{}*,"):
                continue
            pkg_cites_checked += 1
            if not (root / cite).exists():
                errors.append(f"{rel_doc}: broken citation -> {cite}")

    ref_script = root / "packages/coding-agent/scripts/generate-references.sh"
    if not ref_script.is_file():
        errors.append("missing packages/coding-agent/scripts/generate-references.sh")
        ref_rc = -1
    else:
        env = dict(os.environ)
        env["BLOODYPI_BIN"] = str(bin_path.resolve())
        proc = subprocess.run([str(ref_script), "--check"], capture_output=True, text=True, cwd=root, env=env, timeout=60)
        ref_rc = proc.returncode
        if ref_rc != 0:
            msg = (proc.stderr or proc.stdout).strip()
            errors.append(f"generate-references.sh --check failed (rc={ref_rc}): {msg}")

    detail = f"{len(docs)} docs ({catalog_pages} in docs.json), {md_links_checked} md links, {pkg_cites_checked} pkg citations, generate-references --check rc={ref_rc}"
    return len(errors) == 0, detail, errors


def main() -> int:
    default_root = pathlib.Path(__file__).resolve().parents[3]
    default_bin = os.environ.get("BLOODYPI_BIN") or "./bloodypi"
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(default_root), help="Repository root directory")
    ap.add_argument("--bin", dest="bin_path", default=default_bin, help="Path to bloodypi binary")
    default_pi = shutil.which("pi") or str(pathlib.Path.home() / ".local/bin/pi")
    ap.add_argument("--pi-bin", default=default_pi, help="Path to upstream pi binary")
    args = ap.parse_args()

    root = pathlib.Path(args.root).resolve()
    bin_path = pathlib.Path(args.bin_path)
    if not bin_path.is_absolute():
        bin_path = (pathlib.Path.cwd() / bin_path).resolve()
    if not (bin_path.is_file() and os.access(bin_path, os.X_OK)):
        print(f"error: bloodypi binary not executable: {bin_path}", file=sys.stderr)
        return 1

    pi_bin = pathlib.Path(args.pi_bin)

    results = [
        ("oracle-1 draft-2020-12", *run_oracle_1(root, bin_path)),
        ("oracle-2 pi-differential", *run_oracle_2(root, bin_path, pi_bin)),
        ("oracle-3 doc-graph", *run_oracle_3(root, bin_path)),
    ]

    failed = False
    for name, ok, detail, errs in results:
        tag = "ok" if ok else "FAIL"
        print(f"[{tag}] {name}: {detail}")
        if not ok:
            failed = True
            for e in errs:
                print(f"  {e}", file=sys.stderr)

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
