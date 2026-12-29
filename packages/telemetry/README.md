# pi_telemetry

Structured spans, metrics, trace context propagation, in-memory recording, and no-op telemetry layers.

## Purpose and layer

`pi_telemetry` sits in the foundational layer of the 12-package workspace (`workspace.blood`). It has no internal `pi_*` dependencies and is consumed by `pi_durable`, `pi_chord`, `pi_coding_agent`, and `pi_evals`.

## Dependencies and capability grants

`packages/telemetry/package.blood` declares no external dependencies or `caps` grants.

Functions in `src/*.blood` declare the following `needs` capabilities:

- `Telemetry` (effect capability for span and metric recording)
- `std.sys.Clock` (used for span timestamps)

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/types.blood`: Core types `AttributeValue`, `SpanStatus`, `TelemetryCarrier`, `SpanLink`, `SpanOptions`, `SpanEvent`, `SpanRecord`, and clone/constructor helpers (`clone_attribute_value`, `clone_attributes`, `clone_span_status`, `TelemetryCarrier.new`, `TelemetryCarrier.with_traceparent`, `TelemetryCarrier.set_baggage`, `TelemetryCarrier.set_field`, `clone_str_map`).
- `src/metrics.blood`: Metric collection types and methods `MetricKind`, `MetricDefinition`, `MetricSample`, `MetricsCollector`, `MetricsCollector.new`, `MetricsCollector.define`, `MetricsCollector.definition`, `MetricsCollector.definitions`, `MetricsCollector.record`, `MetricsCollector.counter_add`, `MetricsCollector.gauge_set`, `MetricsCollector.histogram_record`, `MetricsCollector.samples`, `MetricsCollector.find_samples`, and `MetricsCollector.clear`.
- `src/memory.blood`: In-memory recorder and span scope helper `with_span`, `MemoryRecorder`, `MemoryRecorder.new`, `MemoryRecorder.start_span`, `MemoryRecorder.end_span`, `MemoryRecorder.add_event`, `MemoryRecorder.add_link`, `MemoryRecorder.set_attributes`, `MemoryRecorder.set_status`, `MemoryRecorder.record_metric`, `MemoryRecorder.inject`, `MemoryRecorder.extract`, `MemoryRecorder.spans`, `MemoryRecorder.settled_spans`, `MemoryRecorder.metrics`, `MemoryRecorder.find_span`, and `MemoryRecorder.reset`.
- `src/noop.blood`: Zero-overhead no-op `Telemetry` service layer.
- `src/render.blood`: Text and JSON formatters `render_spans_text`, `render_metrics_text`, `render_spans_json`, and `render_metrics_json`.
- `src/telemetry_tests.blood`: Conformance tests for spans, carriers, metrics, no-op, memory recording, and rendering.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/telemetry/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_telemetry
```
