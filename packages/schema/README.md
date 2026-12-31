# pi_schema

JSON Schema AST builders, Draft 2020-12 and Draft-7 compiler and validator, annotation tracking, `$defs`/`definitions`/`$id`/`$anchor`/`$dynamicAnchor`/`$dynamicRef` resolution, bounded regex caching, modular TypeBox format validators, 3-pass trust-boundary coercion, and dual JSONPath / RFC 6901 JSON Pointer diagnostics.

## Purpose and layer

`pi_schema` sits in the foundational layer of the 15-package workspace (`workspace.blood`). It has no internal `pi_*` dependencies and is used by `pi_ai`, `pi_mcp`, and `pi_coding_agent` for schema definition, serialization, coercion, and validation.

## Dependencies and capability grants

`packages/schema/package.blood` declares one Blood stdlib dependency:

- `regex` (`source: .Blood`)

Exported functions in `src/` declare no `needs` capabilities.

## Source files and exports

`packages/schema/src/` is 100% runtime-only. All tests and standalone conformance fixtures live under `packages/schema/scripts/test/`.

- `src/lib.blood`: Package root exporting `ready`.
- `src/types.blood`: AST and result types `JsonType`, `SchemaDraft`, `UnresolvedRefPolicy`, `AdditionalProperties`, `Property`, `SchemaKind` (including `BoolSchema`, `Not`, `Conditional`, `TypeSet`, `DynamicRef`, object constraints/dependencies/unevaluated guards, array `prefix_items`/`contains`/Draft-7 tuple `additionalItems`, and string `format`), `Schema`, `ValidationError` (carrying backwards-compatible JSONPath `path` for downstream consumers alongside RFC 6901 `json_pointer_path` and `ValidationError.json_pointer()`), `ValidationResult`, `ParseResult`, `valid_result`, and `invalid_result`.
- `src/shared.blood`: Bounded compiled regex cache `PatternCache` (`DEFAULT_PATTERN_CACHE_CAPACITY`, `precompile`, `get_or_compile`, `is_match`, `is_match_mut`), `compile_pattern`, and `matches_pattern_uncached`.
- `src/builders.blood`: Constructors `str_schema`, `str_schema_with`, `string_format`, `num_schema`, `num_schema_with`, `int_schema`, `int_schema_with`, `bool_schema` (JSON boolean type), `boolean_schema` (`true`/`false` boolean schema), `nul_schema`, `any_schema`, `lit_schema`, `type_union`, `arr_schema`, `arr_schema_with`, `tuple`, `obj_schema`, `obj_schema_with_patterns`, `ref_schema`, `dynamic_ref_schema`, `one_of`, `any_of`, `all_of`, `not_schema`, `conditional`, `nullable`, metadata/modifier helpers (`with_title`, `with_description`, `with_enum`, `with_const`, `with_default`, `with_examples`, `with_deprecated`, `with_defs`, `with_id`, `with_anchor`, `with_dynamic_anchor`, `with_unevaluated_properties`, `with_unevaluated_items`, `with_draft`), `add_definitions`, and `to_json_schema`.
- `src/annotations.blood`: Draft 2020-12 evaluated-property and evaluated-item annotation tracking (`Annotations`) for `unevaluatedProperties` and `unevaluatedItems`.
- `src/resolver.blood`: `$defs`/`definitions`, `$id`/`$anchor`/`$dynamicAnchor`, external `schemas` URI resolution, RFC 6901 JSON Pointer traversal (`Resolver`, `resolve_uri`, `document_of`, `lookup_dynamic_anchor`), and raw JSON Schema parsing (`parse_raw_schema`, `parse_raw_schema_with_draft`, `parse_raw_schema_value`, `parse_raw_schema_value_with_draft`).
- `src/checks.blood`: Primitive JSON Schema predicates (`matches_json_type`, `matches_any_type`, `type_name`, `code_point_len`, `is_finite_f64`, `is_finite_json_number`, `is_json_integer`, `extract_i64`, `is_multiple_f64`, `is_multiple_i64`, `first_duplicate_index`, `json_eq`) and raw JSON Schema validation (`validate_raw_json_schema`, `validate_raw_json_schema_value`, `is_valid_json_schema`).
- `src/validator.blood`: `ValidationContext`, fast boolean engine (`check_with_context`, `check_at_base`), diagnostic engine (`validate_with_context`), and backwards-compatible entry points (`validate`, `validate_with_resolver`, `validate_json`). Tracks dynamic scope stacks for `$dynamicRef`, per-call `$ref` memoization, and smart union failure blaming.
- `src/compiler.blood`: `CompileOptions` (`draft`, `assert_formats`, `formats`, `schemas`, `unresolved_refs`, `coerce`), `CompiledSchema`, `compile`, `compile_raw`, `compile_raw_value`, fast `check`/`check_json`, lazy `errors`/`errors_json`, `validate`/`validate_json`, `coerce`, `parse`/`parse_json`, and `pattern_cache_len`.
- `src/coerce.blood`: Full upstream 3-pass coercion (`coerce_value`, `coerce_with_context`, `convert_only`): Pass 1 optional-null stripping, Pass 2 TypeBox conversion rules with re-entry cycle guard and per-call `$ref` memoization, and Pass 3 Ajv-style `coerceTypes` fallback for multi-type unions.
- `src/explain.blood`: Diagnostic formatters (`format_error`, `format_error_pointer`, `explain_errors`, `explain_errors_pointer`, `format_allowed_values`) and RFC 6901 JSON Pointer segment helpers (`escape_json_pointer_segment`, `join_json_pointer_key`, `join_json_pointer_index`).
- `src/formats/lib.blood`: Clean format dispatcher (`known_formats`, `is_known_format`, `validate_format`, `FormatEntry`, `FormatRegistry`, and `is_*` convenience re-exports).
- `src/formats/typebox/`: Focused per-format validators mirroring upstream TypeBox layout: `common.blood`, `date.blood`, `date_time.blood`, `duration.blood`, `email.blood`, `hostname.blood`, `idn_email.blood`, `idn_hostname.blood`, `ipv4.blood`, `ipv6.blood`, `iri.blood`, `iri_reference.blood`, `json_pointer.blood`, `json_pointer_uri_fragment.blood`, `regex.blood`, `relative_json_pointer.blood`, `time.blood`, `uri.blood`, `uri_reference.blood`, `uri_template.blood`, `url.blood`, and `uuid.blood`.

## Tests and fixtures

- `scripts/test/schema_tests.blood`: Unit and property tests for builders, Draft 2020-12 / Draft-7 validation, annotations, resolver, coercion, diagnostics, and serialization.
- `scripts/test/formats_tests.blood`: Positive and negative tests for all 21 string format validators and schema format integration.
- `scripts/test/coerce_tests.blood`: 3-pass coercion, TypeBox conversion rules, pass priority, cycle guard, and deep recursive union memoization tests.
- `scripts/test/compiler_tests.blood`: `CompileOptions`, `FormatRegistry`, external `schemas`, `unresolved_refs`, `$dynamicRef`/`$dynamicAnchor`, Draft-7 `dependencies`/`additionalItems`, RFC 6901 pointers, smart union blaming, `PatternCache`, and `check(v) == errors(v).is_empty()` invariant tests.
- `scripts/test/conformance_tests.blood` and `scripts/test/fixtures/` (`draft2020-12.json`, `draft7.json`, `format2020-12.json`, `remotes.json`): Standalone vendored JSON-Schema-Test-Suite Draft 2020-12, Draft-7, and format assertion conformance suite.

## Path formatting note

`ValidationError.path` preserves JSONPath syntax (`$`, `$.foo.bar[1]`) for backwards compatibility with downstream consumers (`packages/coding-agent/src/extensions/mcp/config.blood`, `packages/coding-agent/src/core/keybindings.blood`, `packages/coding-agent/scripts/test/schemas_tests.blood`). Every `ValidationError` also populates `json_pointer_path` (RFC 6901: `""` for root, `"/foo/bar/1"` with `~0`/`~1` escaping), exposed via `ValidationError.json_pointer()` and `pi_schema.explain.explain_errors_pointer()`.

## Check and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/schema
blood --db "$DB" test packages/schema/scripts/test
```
