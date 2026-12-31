# pi_schema

JSON Schema AST builders, Draft 2020-12 and Draft-7 validation, annotation tracking, `$defs`/`$id`/`$anchor` resolution, raw JSON Schema parsing, all 21 standard string formats, trust-boundary coercion, and diagnostic formatting.

## Purpose and layer

`pi_schema` sits in the foundational layer of the 15-package workspace (`workspace.blood`). It has no internal `pi_*` dependencies and is used by `pi_ai`, `pi_mcp`, and `pi_coding_agent` for schema definition, serialization, coercion, and validation.

## Dependencies and capability grants

`packages/schema/package.blood` declares one Blood stdlib dependency:

- `regex` (`source: .Blood`)

Exported functions in `src/` declare no `needs` capabilities.

## Source files and exports

`packages/schema/src/` is 100% runtime-only. All tests live under `packages/schema/scripts/test/`.

- `src/lib.blood`: Package root exporting `ready`.
- `src/types.blood`: AST and result types `JsonType`, `SchemaDraft`, `AdditionalProperties`, `Property`, `SchemaKind` (including `BoolSchema`, `Not`, `Conditional`, `TypeSet`, object `min_properties`/`max_properties`/`property_names`/`dependent_required`/`dependent_schemas`/`unevaluated_properties`, array `prefix_items`/`contains`/`min_contains`/`max_contains`/`unevaluated_items`, and string `format`), `Schema`, `ValidationError`, `ValidationResult`, `valid_result`, and `invalid_result`.
- `src/builders.blood`: Constructors `str_schema`, `str_schema_with`, `string_format`, `num_schema`, `num_schema_with`, `int_schema`, `int_schema_with`, `bool_schema` (JSON boolean type), `boolean_schema` (`true`/`false` boolean schema), `nul_schema`, `any_schema`, `lit_schema`, `type_union`, `arr_schema`, `arr_schema_with`, `tuple`, `obj_schema`, `obj_schema_with_patterns`, `ref_schema`, `one_of`, `any_of`, `all_of`, `not_schema`, `conditional`, `nullable`, metadata/modifier helpers (`with_title`, `with_description`, `with_enum`, `with_const`, `with_default`, `with_examples`, `with_deprecated`, `with_defs`, `with_id`, `with_anchor`, `with_unevaluated_properties`, `with_unevaluated_items`, `with_draft`), `add_definitions`, and `to_json_schema`.
- `src/annotations.blood`: Draft 2020-12 evaluated-property and evaluated-item annotation tracking (`Annotations`) for `unevaluatedProperties` and `unevaluatedItems`.
- `src/resolver.blood`: `$defs`/`definitions`, `$id`/`$anchor`, JSON Pointer resolution (`Resolver`, `resolve_uri`, `document_of`), and raw JSON Schema parsing (`parse_raw_schema`, `parse_raw_schema_value`).
- `src/checks.blood`: Primitive JSON Schema predicates (`matches_json_type`, `matches_any_type`, `type_name`, `code_point_len`, `extract_i64`, `is_multiple_f64`, `is_multiple_i64`, `first_duplicate_index`, `json_eq`) and raw JSON Schema validation (`validate_raw_json_schema`, `validate_raw_json_schema_value`, `is_valid_json_schema`).
- `src/validator.blood`: Draft 2020-12 and Draft-7 validators `validate`, `validate_with_resolver`, and `validate_json`.
- `src/formats/lib.blood`: All 21 upstream string format validators (`validate_format`, `is_known_format`, `known_formats`, plus per-format helpers for `date`, `time`, `date-time`, `duration`, `email`, `idn-email`, `hostname`, `idn-hostname`, `ipv4`, `ipv6`, `uri`, `uri-reference`, `iri`, `iri-reference`, `uri-template`, `url`, `uuid`, `json-pointer`, `json-pointer-uri-fragment`, `relative-json-pointer`, `regex`). Unknown format names return `false` from `validate_format` and are treated as annotation-only during schema validation.
- `src/coerce.blood`: Trust-boundary coercion helper `coerce_value`.
- `src/explain.blood`: Diagnostic formatters `explain_errors` and `format_error`.
- `scripts/test/schema_tests.blood`: Unit and property tests for builders, Draft 2020-12 / Draft-7 validation, annotations, resolver, coercion, diagnostics, and serialization.
- `scripts/test/formats_tests.blood`: Positive and negative tests for all 21 string format validators and schema format integration.

## Check and test

```bash
DB=$(mktemp -d /var/tmp/blood-XXXX)
TMPDIR=/var/tmp blood --db "$DB" check
TMPDIR=/var/tmp blood --db "$DB" lint packages/schema
TMPDIR=/var/tmp blood --db "$DB" test packages/schema/scripts/test
```
