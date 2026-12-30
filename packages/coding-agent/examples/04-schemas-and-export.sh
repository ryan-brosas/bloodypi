#!/usr/bin/env bash
# Lists the config schemas, checks the committed copies, and prints one.
# Run: packages/coding-agent/examples/04-schemas-and-export.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
BIN=${BLOODYPI_BIN:-./bloodypi}

"$BIN" schemas list
"$BIN" schemas check --dir packages/coding-agent/schemas
"$BIN" schemas print theme | python3 -c 'import json,sys; d=json.load(sys.stdin); print("theme schema id:", d["$id"])'
