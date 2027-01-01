#!/usr/bin/env bash
# Regenerate or verify packages/ai/src/catalog_generated.blood using pi_ai.catalog.generate.
#
# Usage: generate-catalog.sh [--check|--write] [--output PATH]
#   (default)  regenerates packages/ai/src/catalog_generated.blood (--write)
#   --check    verifies catalog invariants and zero drift (--check)

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT"

mode="--write"
output_path="$ROOT/packages/ai/src/catalog_generated.blood"
while [[ $# -gt 0 ]]; do
    case "$1" in
        --check)
            mode="--check"
            shift
            ;;
        --write)
            mode="--write"
            shift
            ;;
        --output)
            if [[ $# -lt 2 ]]; then
                echo "Usage: generate-catalog.sh [--check|--write] [--output PATH]" >&2
                exit 2
            fi
            if [[ "$2" == /* ]]; then
                output_path="$2"
            else
                output_path="$ROOT/$2"
            fi
            shift 2
            ;;
        *)
            echo "Usage: generate-catalog.sh [--check|--write] [--output PATH]" >&2
            exit 2
            ;;
    esac
done

export TMPDIR=/var/tmp
TMP_RUN="$(mktemp -d /var/tmp/blood-catgen-XXXX)"
cleanup() {
    rm -rf -- "$TMP_RUN"
}
trap cleanup EXIT

# Blood restricts `provide { std.sys.Host }` to root binary packages not listed in
# any workspace member's `deps`. Stage a tiny root runner around `packages/ai` in
# TMPDIR so `pi_ai.catalog.generate.run_main` runs natively with zero workspace edits.
mkdir -p "$TMP_RUN/packages/catalog-cli/src"
cp -R "$ROOT/packages/schema" "$TMP_RUN/packages/schema"
cp -R "$ROOT/packages/telemetry" "$TMP_RUN/packages/telemetry"
cp -R "$ROOT/packages/ai" "$TMP_RUN/packages/ai"

cat > "$TMP_RUN/workspace.blood" <<'EOF'
Workspace {
    toolchain: "0.0.30"
    members: ["packages/schema", "packages/telemetry", "packages/ai", "packages/catalog-cli"]
    grants: [
        Grant { via: ["http", "tls.io"], source: .Blood, caps: [.Fs, .Net] }
        Grant { via: ["http", "schedule"], source: .Blood, caps: [.Clock] }
    ]
}
EOF

cat > "$TMP_RUN/packages/catalog-cli/package.blood" <<'EOF'
Package {
    name: "pi_ai_catalog_cli"
    version: "0.1.0"
    entry: "pi_ai_catalog_cli.main"
    deps: [
        Dep { name: "pi_ai", caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
}
EOF

cat > "$TMP_RUN/packages/catalog-cli/src/main.blood" <<'EOF'
// Root CLI runner for pi_ai.catalog.generate.
namespace pi_ai_catalog_cli

pub fn main() -> u8 {
    provide { std.sys.Host } {
        pi_ai.catalog.generate.run_main()
    }
}
EOF

DB_DIR="${BLOOD_CATALOG_DB:-$TMP_RUN/db}"
(
    cd "$TMP_RUN"
    blood pkg lock --offline >/dev/null
    blood --db "$DB_DIR" run --offline pi_ai_catalog_cli.main -- "$mode" --output "$output_path"
)
