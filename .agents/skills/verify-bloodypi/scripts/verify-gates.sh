#!/usr/bin/env bash
set -euo pipefail

FAST=0
for arg in "$@"; do
  case "$arg" in
    --fast) FAST=1 ;;
    -h|--help)
      echo "Usage: $0 [--fast]"
      echo "  --fast  Run check, lint, and debug tests only (skip --release tests and release build)."
      exit 0
      ;;
    *)
      echo "Unknown argument: $arg" >&2
      exit 2
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null)"; then
  :
else
  ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd)"
fi
cd "$ROOT"

export TMPDIR=/var/tmp
DB="$(mktemp -d /var/tmp/blood-XXXX)"
trap 'rm -rf "$DB"' EXIT

run_step() {
  local label="$1"
  shift
  echo "==> $label"
  "$@"
}

run_step "blood check" blood --db "$DB" check
run_step "blood lint" blood --db "$DB" lint
run_step "Pi suite coverage" ./test.sh scripts/test-suite.test.sh
run_step "blood test (debug)" ./test.sh blood --db "$DB" test

if [[ "$FAST" -eq 0 ]]; then
  run_step "blood test (release)" ./test.sh blood --db "$DB" test --release
  run_step "blood build (release)" blood --db "$DB" build pi_coding_agent.main --release -o ./bloodypi
  strip ./bloodypi
  BIN_BYTES="$(wc -c < ./bloodypi)"
  BIN_MIB="$(awk -v b="$BIN_BYTES" 'BEGIN { printf "%.2f MiB", b / 1048576 }')"
  echo ""
  echo "PASS: check, lint, test (debug), test (release), build+strip (./bloodypi: ${BIN_BYTES} bytes / ${BIN_MIB})"
else
  echo ""
  echo "PASS (fast): check, lint, test (debug)"
fi
