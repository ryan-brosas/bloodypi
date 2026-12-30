#!/usr/bin/env bash
#
# Regenerate or verify packages/coding-agent/schemas/*.schema.json.
#
# Usage: generate-schemas.sh [--check]
#   (default)  bloodypi schemas generate --out packages/coding-agent/schemas
#   --check    bloodypi schemas check --dir packages/coding-agent/schemas
#              exits non-zero when a committed schema is stale.
#
# Uses $BLOODYPI_BIN or ./bloodypi when executable, otherwise builds a release
# binary into a temp dir.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
SCHEMAS="packages/coding-agent/schemas"
cd "$ROOT"

mode=generate
case "${1:-}" in
    "") ;;
    --check) mode=check ;;
    *) echo "Usage: generate-schemas.sh [--check]" >&2; exit 2 ;;
esac

bin="${BLOODYPI_BIN:-$ROOT/bloodypi}"
if [[ ! -x "$bin" ]]; then
    export TMPDIR=/var/tmp
    tmp="$(mktemp -d /var/tmp/blood-XXXX)"
    bin="$tmp/bloodypi"
    blood --db "$tmp/db" build pi_coding_agent.main --release -o "$bin"
fi

if [[ "$mode" == check ]]; then
    exec "$bin" schemas check --dir "$SCHEMAS"
fi
"$bin" schemas generate --out "$SCHEMAS"
chmod 0644 "$ROOT/$SCHEMAS"/*.schema.json
