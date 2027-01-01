# pi_schema

Draft 2020-12 and Draft-7 JSON Schema compiler and validator built on a compact flat `CompiledPlan` arena over `std.json.Value` and `std.json.Doc`, with lazy failure explanation, 3-pass trust-boundary coercion, modular TypeBox format validators (including the 9-file `idna/` tree), `@derive(std.JsonSchema)` integration, and RFC 6901 JSON Pointer diagnostics.

## Purpose and layer

`pi_schema` sits in the foundational layer of the 15-package workspace (`workspace.blood`). It has no internal `pi_*` dependencies and is used by `pi_ai`, `pi_mcp`, `pi_agent`, `pi_bloodmode`, and `pi_coding_agent` for schema definition, serialization, coercion, and validation.

## Dependencies and capability grants

`packages/schema/package.blood` declares one Blood stdlib dependency:

- `regex` (`source: .Blood`)

Exported functions in `src/` declare no `needs` capabilities.

## Source files and exports

`packages/schema/src/` is 100% runtime-only and contains `44` `.blood` files (`43` upstream counterparts of `upstream-pi/packages/schema/src/` plus `src/pool.blood`). All tests and standalone conformance fixtures live under `packages/schema/scripts/test/`.

- `src/lib.blood`: Package root exporting `ready`, `equal`, and `@derive(std.JsonSchema)` bridges (`compile_type`, `check_type`, `validate_type`, `decode_validated`).
- `src/types.blood`: Dialect and result types (`JsonType`, `SchemaDraft`, `UnresolvedRefPolicy`, `ValidationError` using RFC 6901 JSON Pointer `path` with `ValidationError.json_pointer()`, `ValidationResult`, `ParseResult`, `valid_result`, `invalid_result`) plus the compatibility AST types (`Schema`, `Property`, `SchemaKind`, `AdditionalProperties`).
- `src/shared.blood`: `CompiledRegex` (zero-heap ASCII specializations plus out-of-line RE2 matcher index), raw RE2 `compile_pattern`, ECMA-262 escape-translating `compile_ecma_pattern`, zero-copy `is_match_matcher`, and bounded `PatternCache`.
- `src/resolver.blood`: Map-indexed `$defs`/`definitions`, `$id`/`$anchor`/`$dynamicAnchor`, external `raw_schemas` URI resolution, zero-alloc JSON Pointer traversal (`SchemaLoc`, `Resolved`, `Resolver`, `resolve_uri`, `document_of`, `is_schema_object`, `decode_pointer_segment`, `append_pointer`), and legacy `parse_raw_schema*` compatibility parsers.
- `src/annotations.blood`: Draft 2020-12 `Annotations` and `AnnotatingNode` for `unevaluatedProperties` and `unevaluatedItems`.
- `src/checks.blood`: Compact flat-arena `CompiledPlan` (`CheckNode`, `DeclaredProp` 40B, `LeafCheck` 12B, inline `Vec` arenas, out-of-line `re2_matchers`), zero-allocation `eval_plan`/`eval_node`/`eval_ann_node` over borrowed `std.json.Value`, `std.json.Doc` raw-byte evaluator (`eval_doc_plan`), exact arbitrary-precision decimal helpers on `std.json.Number.text`, `deep_equal`, and legacy `validate_raw_json_schema*`.
- `src/compiler.blood`: `CompileOptions`, `CompiledSchema`, `compile`, `compile_raw`, `compile_raw_value`, `compile_raw_value_owned`, `compile_sub_value`, `compile_ann_sub_value`, `@derive(std.JsonSchema)` helpers (`compile_type`, `check_type`, `validate_type`, `decode_validated`), fast `check`/`check_bytes`/`check_json`, lazy `errors`/`errors_json`, single-check `validate`/`validate_json`, `coerce`, `convert_only`, and `parse`/`parse_json`.
- `src/validator.blood`: Thin high-level `validate`/`validate_json` wrappers delegating to `compile(schema, CompileOptions { assert_formats: true })`.
- `src/explain.blood`: Lazy RFC 6901 JSON Pointer explainer (`explain_compiled`), tagged-union and deepest-path union blaming, `(doc_id, ptr, path)` `$ref` memoization, formatters (`format_error`, `format_error_pointer`, `explain_errors`, `explain_errors_pointer`, `format_allowed_values`), and pointer helpers (`escape_json_pointer_segment`, `join_json_pointer_key`, `join_json_pointer_index`).
- `src/coerce.blood`: Lazy 3-pass copy-on-write coercion (`coerce_compiled`, `convert_only_compiled`, legacy `coerce_value`): Pass 1 optional-null stripping, Pass 2 TypeBox 1.3.27 conversion rules with re-entry cycle guard and `$ref` memoization, and Pass 3 Ajv-style `coerceTypes`.
- `src/builders.blood`: Upstream-style JSON builders (`json_str`, `json_num`, `json_int`, `json_bool`, `json_nul`, `json_unknown`, `json_lit`, `json_one_of`, `json_union`, `json_nullable`, `json_arr`, `json_tuple`, `json_map`, `json_recursive`, `json_opt`, `json_req`, `json_obj`, `json_bytes`, `json_unsafe`), direct `to_json_value`, plus legacy AST builders and `to_json_schema`.
- `src/formats/lib.blood`: Format dispatcher (`resolve_builtin_format`, `FormatRegistry.resolve`, `known_formats`, `is_known_format`, `validate_format`, `FormatEntry`, `FormatRegistry`, and 21 `is_*` exports).
- `src/formats/typebox/`: All 21 per-format validators mirroring upstream TypeBox (`regex.blood` intentionally stays on Blood's linear-time RE2 engine) plus the 9-file `idna/` hierarchy (`lib.blood`, `hostname.blood`, `idn_hostname.blood`, `format/{bidi,puny}.blood`, `label/{ascii,puny,unicode}.blood`, `pattern/pattern.blood`).

## Tests, benchmarks, and fixtures

- `scripts/test/conformance_tests.blood` and `scripts/test/fixtures/{json-schema-test-suite,meta-schemas}`: All 144 official JSON-Schema-Test-Suite files (784 groups, 4,213 tests across Draft 2020-12 and Draft-7 core, optional, and format suites) plus 36 remotes and 9 meta-schemas. Enforces `errors(v).is_empty() == check(v)` and `check_bytes(utf8) == check(v)` on every test, strict fail-if-passes on the 9 upstream `UPSTREAM_KNOWN_FAILURES`, and strict fail-if-passes on the 18 `RE2_FORMAT_REGEX_DIVERGENCE` entries (9 identical cases in Draft 2020-12 and Draft-7 `optional/format/ecmascript-regex`).
- `scripts/test/upstream_{equal,shared,builders,validator,coerce,coerce_typebox}_tests.blood`: Ported JSON-applicable upstream unit suites.
- `scripts/test/{schema,formats,coerce,compiler}_tests.blood`: Legacy and integration suites using RFC 6901 JSON Pointers.
- `scripts/test/{zero_alloc,derive_schema,fuzz}_tests.blood`: `@budget(max_heap_allocs: 0, max_buffer_copies: 0)` fast-path enforcement, `@derive(std.Json, std.JsonSchema)` round-trips, and property/fuzz invariants (`blood test --fuzz`).
- `scripts/bench/{cases_bench,alloc_probe,corpus_bench,raw_bytes_bench,explain_coerce_bench}.blood`: Upstream `cases.ts` speed/compile benchmarks, `corpus.ts` setup/3,200-schema memory probes, raw-byte evaluator checks, and `explain`/`coerce` benchmarks.

## Path formatting

`ValidationError.path` uses RFC 6901 JSON Pointer syntax (`""` for root, `"/foo/bar/1"` with `~` escaped as `~0` and `/` escaped as `~1`), matching `upstream-pi/packages/schema`. `ValidationError.json_pointer()` returns `err.path.clone()`, and `pi_schema.explain.format_error_pointer()` delegates to `pi_schema.explain.format_error()` for downstream callers.

## Check and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB" check packages/schema packages/ai packages/mcp packages/agent
blood --db "$DB" test packages/schema/scripts/test
blood --db "$DB" test --release packages/schema/scripts/test/zero_alloc_tests.blood
blood --db "$DB" test --fuzz 500 packages/schema/scripts/test/fuzz_tests.blood
```
