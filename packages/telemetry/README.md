# pi_telemetry

Structured spans, typed telemetry schemas, backend-neutral trace/metric store queries, metrics, opaque trace context propagation, in-memory recording, no-op telemetry layers, chronological trace forest rendering, and adapter conformance checks.

## Purpose and layer

`pi_telemetry` sits in the foundational layer of the 15-package workspace (`workspace.blood`). It has no internal `pi_*` dependencies and is consumed by `pi_durable`, `pi_chord`, `pi_coding_agent`, and `pi_evals`.

## Dependencies, batches, and capability grants

`packages/telemetry/package.blood` declares no external dependencies or `caps` grants, and defines two batches:

- `pi_telemetry`: runtime-only sources (`packages/telemetry/src/*.blood`, including `src/testing/*.blood`)
- `tests`: test-only leaf batch (`packages/telemetry/scripts/test/*.blood`)

Functions in `src/*.blood` declare the following `needs` capabilities:

- `Telemetry` (effect capability for span and metric recording)
- `MemoryControl` (inspection and reset capability for `MemoryTelemetry`)
- `std.sys.Clock` (used by `MemoryTelemetry` for span timestamps)

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/types.blood`: Core types `AttributeValue` (scalar and list variants `Str`, `Int`, `Float`, `Bool`, `StrList`, `IntList`, `FloatList`, `BoolList`), `SpanStatus`, `TelemetryCarrier` (with opaque key-value helpers `from_fields`, `get_field`, `has_field`, `to_fields`, `is_empty`), `SpanLink`, `SpanOptions`, `SpanEvent`, `SpanRecord`, and clone helpers.
- `src/metrics.blood`: `MetricKind` (`Counter`, `UpDownCounter`, `Gauge`, `Histogram`), `MetricDefinition`, `MetricSample`, `MetricsCollector`, `record_up_down_counter`, and `up_down_counter_sample`.
- `src/schema.blood`: Typed telemetry schema definitions (`Cardinality`, `AttributeType`, `AttributeSchemaDef`, `ParentRule`, `EventSchemaDef`, `SpanSchemaDef`, `MetricSchemaDef`, `TelemetrySchema`, `SchemaViolation`, `ValidationResult`), validators (`validate_span_against_schema`, `validate_metric_against_schema`, `validate_trace_against_schema`, `validate_schema_definitions`), and `redact_sensitive_attributes`.
- `src/store.blood`: Backend-neutral `TelemetryStore` snapshot types (`StoredSpan`, `StoredTrace`, `StoredMetric`), queries (`TraceQuery`, `TracePage`, `MetricQuery`), converters (`stored_span_from_record`, `stored_spans_from_records`, `stored_metric_from_sample`), and readers (`query_traces_from_spans`, `get_trace_by_id`, `query_metrics_from_samples`).
- `src/memory.blood`: `Telemetry` and `MemoryControl` services, `with_span`, `extract_parent_or_root` (root fallback on absent/invalid/unknown carriers), `MemoryRecorder`, and `MemoryTelemetry`.
- `src/noop.blood`: Zero-overhead no-op `Telemetry` service layer (`NoopTelemetry`).
- `src/render.blood`: Compact text, chronological forest, and JSON renderers (`render_spans_text`, `render_trace_forest`, `render_metrics_text`, `render_spans_json`, `render_metrics_json`).
- `src/testing/lib.blood` and `src/testing/conformance.blood`: Reusable adapter conformance report types and checks (`verify_memory_adapter_conformance`, `verify_noop_adapter_conformance`, `verify_noop_service_conformance`).
- `scripts/test/telemetry_tests.blood` and `scripts/test/conformance_tests.blood`: Package unit, store, schema, rendering, and adapter conformance tests.

## Check and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/telemetry
blood --db "$DB" test packages/telemetry/scripts/test
```
