# pi_schema

JSON Schema AST builders, draft 2020-12 and draft 7 validation, trust-boundary coercion, and diagnostic formatting.

## Purpose and layer

`pi_schema` sits in the foundational layer of the 15-package workspace (`workspace.blood`). It has no internal `pi_*` dependencies and is used by `pi_coding_agent` for schema validation.

## Dependencies and capability grants

`packages/schema/package.blood` declares one Blood stdlib dependency:

- `regex` (`source: .Blood`)

Exported functions in `src/*.blood` declare no `needs` capabilities.

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/types.blood`: AST and validation types `AdditionalProperties`, `Property`, `SchemaKind`, `Schema`, `ValidationError`, `ValidationResult`, `valid_result`, and `invalid_result`.
- `src/builders.blood`: Schema constructors `str_schema`, `str_schema_with`, `num_schema`, `num_schema_with`, `int_schema`, `int_schema_with`, `bool_schema`, `nul_schema`, `any_schema`, `lit_schema`, `arr_schema`, `arr_schema_with`, `obj_schema`, `one_of`, `any_of`, `all_of`, `nullable`, `with_title`, `with_description`, `with_enum`, `with_const`, and `to_json_schema`.
- `src/validator.blood`: Draft 2020-12 and draft 7 validators `validate` and `validate_json`.
- `src/coerce.blood`: Trust-boundary coercion helper `coerce_value`.
- `src/explain.blood`: Diagnostic formatter `explain_errors`.
- `src/schema_tests.blood`: Unit tests for builders, validation, coercion, diagnostics, and serialization.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/schema/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_schema
```
