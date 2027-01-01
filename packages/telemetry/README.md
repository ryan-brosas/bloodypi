# pi_telemetry

Structured spans, metrics, opaque propagation handles, in-memory recording with intrusive arena slabs, backend-neutral trace/metric store queries, JS-exact chronological trace rendering, serializable telemetry schema types, and adapter/store conformance suites mirroring `upstream-pi/packages/telemetry/src/`.

## Layout (8 runtime files)

`packages/telemetry/src/` contains the exact 8-file upstream core (no `src/compat/` legacy shims):

- `src/lib.blood` (`pi_telemetry`):
  - Core attribute, span, link, status, store snapshot, and query types (`AttributeValue`, `SpanError`, `SpanStatus`, `SpanLink`, `SpanOptions`, `StoredEvent`, `StoredLink`, `StoredSpan`, `StoredTrace`, `TraceQuery`, `TracePage`, `MetricQuery`, `StoredMetric`).
  - Opaque `pub enum TelemetryContextHandle` (`Noop`, `Root`, `Span(SpanHandleData)`, `Extracted(ExtractedHandleData)`, `Inert`) with private-field payload structs `SpanHandleData` / `ExtractedHandleData`, public constructors `noop()`, `root()`, `inert()` (plus recorder-internal `span_handle` / `extracted_handle`), and accessors `is_noop`, `is_root`, `is_inert`, `is_span`, `is_extracted`, `carrier_scope`, `carrier_span`, `carrier_trace`, `to_carrier`, `clone_handle`.
  - Traits `TelemetryAdapter` and `TelemetryStore`, plus `start_span` / `start_child_span` (explicit adapter threading; no public `end()`/`end_span()`).
  - Shareable service `Telemetry` (explicit handles, no ambient span stack, no public `end()`/`end_span()`) and `with_span` / `with_child_span` (`errdefer` settles with `failed = true, error = .None`).
  - `push_js_f64`, `attr_scalar_eq`, clone helpers, and serializable schema types (`define_telemetry_schema`, `TypedSpanStarter`, `create_typed_span_starter`).
- `src/noop.blood` (`pi_telemetry.noop`): zero-allocation `@derive(Copy)` `NoopTelemetryContext`, `NoopTelemetryMetrics`, `NoopTelemetryPropagation`, instruments, factories, and stateless `layer NoopTelemetry: pi_telemetry.Telemetry`.
- `src/metrics.blood` (`pi_telemetry.metrics`): `TelemetryMetricKind` (`Counter`, `UpDownCounter`, `Histogram`), instrument/metric definitions, `TypedTelemetryMetrics`, and `create_typed_metrics` (construction-time duplicate and high-cardinality rejection; zero runtime recording validation).
- `src/memory.blood` (`pi_telemetry.memory`): `InMemoryTelemetryContext` (compact handles, lazy carrier materialization, flat intrusive `AttrNode`/`EventNode`/`LinkNode` arena slabs, `u64`-keyed local CSR grouping + `std.SecureMap` with deterministic `SipKey` for remote trace IDs to avoid `std.Map` `wy_fold` collisions while keeping `needs {}` — not offline crafting against a known key, streaming `std.json.Cursor` cursor parser, `TelemetryClock` + `set_clock_override`/`advance_clock_ms`), `shareable service MemoryControl`, `layer MemoryTelemetry` (`needs { std.sys.Clock }` only via `std.Uuid.v7_from`), and `layer MemoryTelemetryWith(state)`.
- `src/render.blood` (`pi_telemetry.render`): exports only `render_trace(spans: [StoredSpan]) -> str` (`std.SecureMap` with deterministic `SipKey` to avoid `wy_fold` collisions while keeping `needs {}`, zero-clone CSR adjacency, iterative DFS, exact JS `JSON.stringify` float and control-character escaping).
- `src/testing/{lib,types,conformance}.blood`: `TelemetryAdapterFixture`, `TelemetryStoreFixture`, `run_adapter_conformance` (14 cases), and `run_store_conformance` (6 cases).

## Batches and checks

- `pi_telemetry`: runtime sources (`packages/telemetry/src/*.blood`)
- `tests`: leaf test suite (`packages/telemetry/scripts/test/*.blood`)
- `bench`: leaf benchmarks (`packages/telemetry/scripts/bench/*.blood`)
- `worker`: leaf propagation subprocess worker (`packages/telemetry/scripts/worker/*.blood`)

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB" check packages/telemetry
blood --db "$DB" test packages/telemetry/scripts/test
```
