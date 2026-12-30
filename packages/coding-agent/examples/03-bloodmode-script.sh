#!/usr/bin/env bash
# Runs a native bloodmode Lua script and a persistent mesh key through ./bloodypi.
# Run: packages/coding-agent/examples/03-bloodmode-script.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
BIN=${BLOODYPI_BIN:-./bloodypi}
STATE=$(mktemp -d /var/tmp/bloodypi-bm-XXXX)
trap 'rm -rf "$STATE"' EXIT

"$BIN" bloodmode eval 'return 6 * 7' --state-dir "$STATE" | tee /dev/stderr | grep -q 42
"$BIN" bloodmode mesh put greeting '"hello"' --state-dir "$STATE" >/dev/null
"$BIN" bloodmode mesh get greeting --state-dir "$STATE" | grep -q hello
echo "bloodmode example ok"
