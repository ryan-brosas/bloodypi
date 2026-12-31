#!/usr/bin/env bash
# Verify catalog invariants and zero drift for packages/ai/src/catalog_generated.blood.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$SCRIPT_DIR/generate-catalog.sh" --check "$@"
