#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT_DIR"

export TMPDIR=/var/tmp
DB=$(mktemp -d /var/tmp/blood-XXXX)
trap 'rm -rf "$DB"' EXIT

echo "[verify-sanitizers] ASan release suite..."
blood --db "$DB" test --release --asan \
    packages/schema/scripts/test/schema_tests.blood \
    packages/schema/scripts/test/formats_tests.blood \
    packages/coding-agent/scripts/test/session-manager/session_tests.blood \
    packages/coding-agent/scripts/test/compaction_tests.blood \
    packages/coding-agent/scripts/test/edit_write_tests.blood \
    packages/coding-agent/scripts/test/rpc_tests.blood \
    packages/coding-agent/scripts/test/property_fuzz_tests.blood \
    packages/coding-agent/scripts/test/model_verify_tests.blood

echo "[verify-sanitizers] TSan release suite (FileMutationQueue)..."
blood --db "$DB" test --release --tsan \
    packages/coding-agent/scripts/test/property_fuzz_tests.blood \
    -k FileMutationQueue

echo "[verify-sanitizers] TSan release suite (agent + rpc)..."
blood --db "$DB" test --release --tsan \
    packages/agent/scripts/test/agent_tests.blood \
    packages/coding-agent/scripts/test/rpc_tests.blood

echo "[verify-sanitizers] Fuzz suite (100 candidates)..."
blood --db "$DB" test --fuzz 100 \
    packages/coding-agent/scripts/test/property_fuzz_tests.blood

echo "[verify-sanitizers] ALL GATES PASSED"
