#!/usr/bin/env bash
# Match Pi's package groups. Pass remaining arguments through to Blood, e.g. --release or --list.
set -euo pipefail
cd "$(dirname "$0")/.."
suite=${1:?usage: scripts/test-suite.sh <all|coding-agent|durable|chord|other> [blood test flags]}
shift
targets=()
case "$suite" in
    all) ;;
    coding-agent) targets=("packages/coding-agent/scripts/test") ;;
    durable|chord) targets=("packages/$suite") ;;
    other)
        for manifest in packages/*/package.blood; do
            package=${manifest%/package.blood}
            case "$package" in
                packages/coding-agent|packages/durable|packages/chord) continue ;;
            esac
            targets+=("$package")
        done
        ;;
    *) echo "Unknown test suite: $suite" >&2; exit 2 ;;
esac
exec blood test "${targets[@]}" "$@"
