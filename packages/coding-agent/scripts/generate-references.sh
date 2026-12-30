#!/usr/bin/env bash
#
# Regenerate or verify docs/models-configuration.md from Blood source.
#
# Usage: generate-references.sh [--check]
#   (default)  bloodypi schemas references --out docs/models-configuration.md
#   --check    bloodypi schemas references --out docs/models-configuration.md --check
#              exits non-zero when the committed reference doc is stale.
#
# Uses $BLOODYPI_BIN or ./bloodypi when executable, otherwise builds a release
# binary into a temp dir.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
OUT="docs/models-configuration.md"
cd "$ROOT"

mode=generate
case "${1:-}" in
    "") ;;
    --check) mode=check ;;
    *) echo "Usage: generate-references.sh [--check]" >&2; exit 2 ;;
esac

bin="${BLOODYPI_BIN:-$ROOT/bloodypi}"
if [[ ! -x "$bin" ]]; then
    export TMPDIR=/var/tmp
    tmp="$(mktemp -d /var/tmp/blood-XXXX)"
    bin="$tmp/bloodypi"
    blood --db "$tmp/db" build pi_coding_agent.main --release -o "$bin"
fi

if [[ "$mode" == check ]]; then
    exec "$bin" schemas references --out "$OUT" --check
fi
"$bin" schemas references --out "$OUT"
chmod 0644 "$ROOT/$OUT"
