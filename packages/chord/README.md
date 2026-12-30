# pi_chord

Cross-process object hosting contracts, versioned documents, ownership-claimed store, registries, JSON-RPC link transport, and job queues.

## Purpose and layer

`pi_chord` sits in the execution, durability, and object-hosting layer of the 15-package workspace (`workspace.blood`). It depends on `pi_telemetry` and `jsonrpc`.

## Dependencies and capability grants

`packages/chord/package.blood` declares two dependencies:

- `pi_telemetry`
- `jsonrpc` (`source: .Blood`)

Functions in `src/*.blood` declare no `needs` capabilities.

## Source files and exports

- `src/lib.blood`: Package root exporting `ready`.
- `src/contracts.blood`: Contracts and errors `ChordErrorCode`, `ChordError`, `PrincipalKey`, `ContractKind`, `MethodSpec`, and `Contract`.
- `src/documents.blood`: Document history and lookup `DocumentScope`, `DocumentAddress`, `DocumentContent`, `DocumentEntry`, `DocumentHistory`, `DocumentRecord`, `find_document`, and `insert_document`.
- `src/store.blood`: Ownership claims and atomic batching `Claimant`, `OwnerTable`, `DeltaKind`, `StoreDelta`, `MutationOp`, `BatchMutation`, `StoreState`, and `apply_batch`.
- `src/registries.blood`: Provider-keyed registries `RegistryEntry` and `Registry`.
- `src/link.blood`: Framing and in-process transport `LinkMessage`, `encode_link_message`, `decode_link_message`, `frame_message`, `unframe_message`, and `InProcessLink`.
- `src/jobs.blood`: Job queue state transitions `JobStatus`, `JobRecord`, and `JobQueue`.
- `src/host.blood`: Host lifecycle `HostState`, `ChordHost`, `ChordHost.new`, `ChordHost.start`, `ChordHost.apply`, `ChordHost.shutdown`, `ChordHost.register_contract`, `ChordHost.insert_doc`, and `ChordHost.find_doc`.
- `src/chord_tests.blood`: Unit tests for contracts, documents, store, registries, link, jobs, and host.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/chord/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_chord
```
