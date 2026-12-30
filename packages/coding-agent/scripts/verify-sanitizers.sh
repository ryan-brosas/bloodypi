#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT_DIR"

export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-XXXX)
trap 'rm -rf "$DB"' EXIT

echo "[verify-sanitizers] ASan release suite..."
blood --db "$DB" test --release --asan \
    packages/schema/src/schema_tests.blood \
    packages/coding-agent/src/core/session/session_tests.blood \
    packages/coding-agent/src/core/compaction/compaction_tests.blood \
    packages/coding-agent/src/core/tools/edit_write_tests.blood \
    packages/coding-agent/src/modes/rpc/rpc_tests.blood \
    packages/coding-agent/src/tests/property_fuzz_tests.blood \
    packages/coding-agent/src/tests/model_verify_tests.blood

echo "[verify-sanitizers] TSan release suite (FileMutationQueue)..."
blood --db "$DB" test --release --tsan \
    packages/coding-agent/src/tests/property_fuzz_tests.blood \
    -k FileMutationQueue

echo "[verify-sanitizers] TSan release suite (agent + rpc)..."
blood --db "$DB" test --release --tsan \
    packages/agent/src/agent_tests.blood \
    packages/coding-agent/src/modes/rpc/rpc_tests.blood

echo "[verify-sanitizers] Fuzz suite (100 candidates)..."
blood --db "$DB" test --fuzz 100 \
    packages/coding-agent/src/tests/property_fuzz_tests.blood

echo "[verify-sanitizers] ALL GATES PASSED"
