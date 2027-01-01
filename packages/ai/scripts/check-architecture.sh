#!/usr/bin/env bash
# Check packages/ai/src SCC cycles, namespace-to-path alignment, and reachability.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/check-architecture.py" "$@"
