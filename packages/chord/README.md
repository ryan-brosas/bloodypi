# pi_chord

Cross-process object hosting runtime for BloodyPi: contracts and evolution, JSON deltas, versioned watches, bounded output, reactive dependency graphs, versioned documents, ownership-claimed store, registries, JSON-RPC and binary framed links, remote relay, sync outbox, job queues, hot-reload host staging, and typed telemetry schema.

## Purpose and layer

`pi_chord` sits in the execution, durability, and object-hosting layer of the 15-package workspace (`workspace.blood`). It depends on `pi_telemetry` and `jsonrpc`.

## Dependencies and capability grants

`packages/chord/package.blood` declares two dependencies:

- `pi_telemetry`
- `jsonrpc` (`source: .Blood`)

Functions in `src/` declare no `needs` capabilities. All tests live under `scripts/test/` (`src/` is 100% runtime-only).

## Source files and exports

- `src/lib.blood` (`pi_chord`): Package root exporting `ready`.
- `src/contracts.blood` (`pi_chord.contracts`): Contracts and errors `ChordErrorCode`, `ChordError`, `PrincipalKey`, `ContractKind`, `MethodSpec`, and `Contract`.
- `src/contracts/evolve.blood` (`pi_chord.contracts.evolve`): Deterministic BLAKE3 `contract_fingerprint`, `Compatibility`, `EvolutionChange`, `EvolutionReport`, and `check_contract_evolution`.
- `src/delta/lib.blood` (`pi_chord.delta`): JSON delta operations `DeltaOp` (`SetPath`, `DeletePath`, `AppendItem`), `DeltaBatch`, `PendingOps` coalescing, `diff_json_objects`, and `apply_delta_batch`.
- `src/watch.blood` (`pi_chord.watch`): Versioned reactive `WatchCell<T>` (`new`, `get`, `set`, `set_if_changed`, `version`, `changed_since`).
- `src/output.blood` (`pi_chord.output`): Bounded `OutputBuffer` (`Head`/`Tail` retention with exact drop counts), `OutputLimits`, `BoundedOutput`, `bound_output`, `sanitize_output`, and `ProgressState`.
- `src/state/lib.blood` (`pi_chord.state`): Reactive dependency graph `StateGraph` (`register_node`, `add_dependency`, `mark_dirty`, `dirty_nodes_in_order`) with cycle rejection.
- `src/documents.blood` (`pi_chord.documents`): Document history and lookup `DocumentScope`, `DocumentAddress`, `DocumentContent`, `DocumentEntry`, `DocumentHistory`, `DocumentRecord`, `find_document`, and `insert_document`.
- `src/store.blood` (`pi_chord.store`): Ownership claims and atomic batching `Claimant`, `OwnerTable`, `DeltaKind`, `StoreDelta`, `MutationOp`, `BatchMutation`, `StoreState`, and `apply_batch`.
- `src/registries.blood` (`pi_chord.registries`): Provider-keyed registries `RegistryEntry` and `Registry`.
- `src/link.blood` (`pi_chord.link`): JSON-RPC 2.0 framing and in-process transport `LinkMessage`, `encode_link_message`, `decode_link_message`, `frame_message`, `unframe_message`, and `InProcessLink`.
- `src/link/framing.blood` (`pi_chord.link.framing`): Length-prefixed binary frame codec (`DecodedFrame`, `encode_frame`, `encode_frame_str`, `FrameDecoder`) and epoch-fenced channel state (`FencedChannelState`).
- `src/remote/relay.blood` (`pi_chord.remote.relay`): Cross-process routing `ProviderBinding`, `ObjectHold`, `RoutedRequest`, and `RemoteRelay` (`bind_provider`, `hold_object`, `release_object`, `route_request`, `active_holds`).
- `src/sync/outbox.blood` (`pi_chord.sync.outbox`): Session sync outbox `FlushSchedule`, `OutboxEntryState`, `OutboxEntry`, and `SyncOutbox` (`enqueue`, `take_batch`, `ack`, `nack_with_backoff`, `pending_count`).
- `src/jobs.blood` (`pi_chord.jobs`): Job queue state transitions `JobStatus`, `JobRecord`, and `JobQueue`.
- `src/host.blood` (`pi_chord.host`): Host lifecycle `HostState`, `ChordHost`, `ChordHost.new`, `ChordHost.start`, `ChordHost.apply`, `ChordHost.shutdown`, `ChordHost.register_contract`, `ChordHost.insert_doc`, and `ChordHost.find_doc`.
- `src/host/staging.blood` (`pi_chord.host.staging`): Hot-reload staging controller `StagingPhase` (`Idle`, `Staged`, `Draining`, `Active`) and `StagingController` (`stage`, `begin_drain`, `admit_work`, `finish_old_work`, `promote_when_drained`).
- `src/telemetry.blood` (`pi_chord.telemetry`): Typed Chord telemetry vocabulary `chord_telemetry_schema` built with `pi_telemetry.schema`, plus `capped_attribute` and `span_message`.

## Tests

- `scripts/test/chord_tests.blood`: Core unit tests for `ready`, contracts, documents, store, registries, link, jobs, and host.
- `scripts/test/delta_watch_tests.blood`: Tests for `delta`, `watch`, `output`, `state`, and `contracts.evolve`.
- `scripts/test/staging_sync_tests.blood`: Tests for `host.staging`, `link.framing`, `remote.relay`, `sync.outbox`, and `telemetry`.

## Check and test

```bash
DB=$(mktemp -d /var/tmp/blood-XXXX)
TMPDIR=/var/tmp blood --db "$DB" check
TMPDIR=/var/tmp blood --db "$DB" lint packages/chord
TMPDIR=/var/tmp blood --db "$DB" test packages/chord/scripts/test
TMPDIR=/var/tmp blood --db "$DB" test --release packages/chord/scripts/test
```
