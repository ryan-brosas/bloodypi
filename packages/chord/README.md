# pi_chord

Cross-process object hosting runtime for BloodyPi: immutable invocation contexts, typed error/failure/principal/plain-JSON data primitives, strict JSON helpers, 7-verb JSON deltas with wire codec and revision tracker, versioned watches, bounded ANSI-sanitized output, reactive dependency graphs, versioned documents, ownership-claimed store, registries, JSON-RPC and binary framed links, remote relay, sync outbox, job queues, hot-reload host staging, and typed telemetry schema.

## Purpose and layer

`pi_chord` sits in the execution, durability, and object-hosting layer of the 15-package workspace (`workspace.blood`). It depends on `pi_telemetry`, `ansi`, and `jsonrpc` (plus `verify` for test-only property checks).

## Dependencies and capability grants

`packages/chord/package.blood` declares:

- Runtime `deps`:
  - `pi_telemetry`
  - `ansi` (`source: .Blood`)
  - `jsonrpc` (`source: .Blood`)
- Test-only `test_deps`:
  - `verify` (`source: .Blood`)

Runtime functions declare explicit `needs` only where live task/telemetry services are used (`std.tasks.Tasks` for live `CancelToken` checks and `pi_telemetry.memory.Telemetry` for tracing/metrics). All tests live under `scripts/test/` (`src/` is 100% runtime-only).

## Source files and exports

- `src/lib.blood` (`pi_chord`): Package root exporting `ready` and `protocol_version`.
- `src/context/lib.blood` (`pi_chord.context`): Immutable `Context`, `AbortOrigin` (`Local`/`Remote`/`Timeout`/`Shutdown`), `AbortOriginTracker`, `TelemetryContext`, `ContextKey`/`ContextValue`, `background`, `todo`, `with_cancel`, `with_cancel_token`, `without_cancel`, `with_telemetry`, `trace_in`, `is_cancelled`, `is_cancelled_live`, `abort_origin`, and `abort_origin_live`.
- `src/json.blood` (`pi_chord.json`): Strict JSON validation `is_json_value` (rejecting non-finite floats and malformed numbers), `from_f64_strict`, `copy_json`, `clone_json`, `parse_strict_json`, `encode_json`, and `canonical_encode`.
- `src/data/lib.blood` (`pi_chord.data`): Top-level facade for `errors`, `failure`, `principal`, and `plain_json`.
- `src/data/errors.blood` (`pi_chord.data.errors`): `PROTOCOL_VERSION`, `ErrorCode`, `InvalidReason`, `ChordError` (with `reason`, `details`, `details_message`), `PluginError`, `invalid`, `forbidden`, `unavailable`, `released`, `aborted`, `allowed_reasons`, and `chord_error_from_json`.
- `src/data/failure.blood` (`pi_chord.data.failure`): `FailureKind`, `FailureCause`, `BrokenOpen`, `broken`, `waiting_for` (bounded 500-char root-preserving chains), and `same_cause`.
- `src/data/principal.blood` (`pi_chord.data.principal`): `Principal`, `PrincipalKey`, `principal_key`, `principal_key_with`, and `canonical_json`.
- `src/data/plain_json.blood` (`pi_chord.data.plain_json`): Stack-safe structural JSON equality without serialization (`plain_json_eq`, `plain_json_eq_skip`, `clone_plain_json`, `is_plain_json`).
- `src/delta/lib.blood` (`pi_chord.delta`): Top-level facade for the 7-verb delta engine (`diff_revisions`, `apply`, `apply_immutable`, `apply_immutable_batches`, `encode_ops`, `decode_ops`, `DeltaBatch`, `diff_json_objects`, `apply_delta_batch`).
- `src/delta/ops.blood` (`pi_chord.delta.ops`): 7-verb `DeltaOp` (`Replace`, `Set`, `Delete`, `Append`, `Truncate`, `Splice`, `Move`), `PathSeg`, `DeltaError`, path safety, permutation validation, and UTF-8-safe `overlap`.
- `src/delta/apply.blood` (`pi_chord.delta.apply`): Strict `apply`, `apply_immutable`, and `apply_immutable_batches` with dense-array and path-safety validation.
- `src/delta/diff.blood` (`pi_chord.delta.diff`): Compact `diff_revisions` with string prefix/rolling-window detection, array shift/permutation/LCS matching, and cost/count fallback to `Replace`.
- `src/delta/pending.blood` (`pi_chord.delta.pending`): `PendingOps` slow-consumer accumulator with leaf-op folding, path overlap detection, and `MAX_PENDING_OPS` (10,000) collapse to `Replace`.
- `src/delta/codec.blood` (`pi_chord.delta.codec`): Path-interning and batch-scoped arity-omitting `Encoder` / `Decoder`, `WireOp`, `encode_ops` / `decode_ops`, and JSON/byte wire codecs.
- `src/delta/tracker.blood` (`pi_chord.delta.tracker`): Immutable revision `Tracker`, `Draft` (with O(chunk) `append_text`), and `Prepared` adoption lifecycle with competitor staleness.
- `src/watch.blood` (`pi_chord.watch`): `WatchEnd`, `WatchRevision<T>`, `WatchEvent<T>`, `Watch<T>` (with `PendingOps` folding and immediate snapshot delivery), `NativeWatch<T>` (with 100-item backlog collapse), `WatchHandle`, and `WatchCell<T>`.
- `src/output.blood` (`pi_chord.output`): `OutputMode` (`Head`/`Tail`), `OutputLimits`, `OutputSkip`, `OutputSlice`, `BoundedOutput`, `OutputBuffer` (streaming UTF-8 decoding, tail compaction, ANSI sanitization via `ansi.strip_into`), `bound_output_slice`, `bound_output`, `sanitize_output`, adaptive `Progress`, and `ProgressState`.
- `src/telemetry.blood` (`pi_chord.telemetry`): Canonical Chord span/event/metric constants, `chord_telemetry_schema` over `pi_telemetry.schema`, `capped_attribute`, `host_attribute`, `span_message`, `span_failed`, `ended_outcome`, `carrier_of`, `parent_of`, and metric recording helpers.
- `src/contracts.blood` (`pi_chord.contracts`), `src/contracts/evolve.blood` (`pi_chord.contracts.evolve`), `src/state/lib.blood` (`pi_chord.state`), `src/documents.blood` (`pi_chord.documents`), `src/store.blood` (`pi_chord.store`), `src/registries.blood` (`pi_chord.registries`), `src/link.blood` (`pi_chord.link`), `src/link/framing.blood` (`pi_chord.link.framing`), `src/remote/relay.blood` (`pi_chord.remote.relay`), `src/sync/outbox.blood` (`pi_chord.sync.outbox`), `src/jobs.blood` (`pi_chord.jobs`), `src/host.blood` (`pi_chord.host`), `src/host/staging.blood` (`pi_chord.host.staging`): Existing higher-layer Chord modules preserved for Slices C2–C5.

## Tests

- `scripts/test/context_tests.blood`: Context roots, typed layering, pure and live `CancelSource`/`CancelToken` cancellation, `AbortOriginTracker`, `without_cancel`, and `trace_in` telemetry spans.
- `scripts/test/data_tests.blood`: `ChordError` protocol table and envelope validation, `PluginError`, `FailureCause` / `broken` / `waiting_for`, `Principal` / `PrincipalKey`, strict JSON validation, and deep `plain_json_eq`.
- `scripts/test/delta_tests.blood`: 7-verb unit tests, `diff_revisions`, `apply` / `apply_immutable_batches`, `PendingOps` folding and 10,000-op overflow, `Encoder` / `Decoder` interning and recovery, `Tracker` / `Draft` lifecycle, and `verify.property` shrinking property suites.
- `scripts/test/watch_tests.blood`: `Watch<T>` snapshots, slow-consumer `PendingOps` folding and overflow, recoverable failures, terminal `WatchEnd` delivery, live `CancelToken` observation, `WatchHandle`, and `NativeWatch<T>`.
- `scripts/test/output_tests.blood`: ANSI/control sanitization via `ansi`, UTF-8-safe head/tail bounding, streaming UTF-8 byte decoding, `OutputSkip` accounting, tail compaction, and adaptive `Progress` pacing.
- `scripts/test/chord_tests.blood`, `scripts/test/delta_watch_tests.blood`, `scripts/test/staging_sync_tests.blood`: Existing Chord integration and higher-layer tests.

## Check and test

```bash
export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-XXXX)
blood --db "$DB" check
blood --db "$DB" lint packages/chord
blood --db "$DB" test packages/chord/scripts/test
blood --db "$DB" test --release packages/chord/scripts/test
```
