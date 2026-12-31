#!/usr/bin/env bash
# Match Pi's package groups and balanced CI release shards. Pass remaining arguments through to Blood, e.g. --release or --list.
set -euo pipefail
cd "$(dirname "$0")/.."
suite=${1:?usage: scripts/test-suite.sh <all|coding-agent|durable|chord|other|ci-core|ci-coding-agent|ci-rest> [blood test flags]}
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
    ci-core)
        targets=(
            "packages/schema"
            "packages/telemetry"
            "packages/env"
            "packages/ai"
            "packages/mcp"
            "packages/agent"
            "packages/tui"
        )
        ;;
    ci-coding-agent)
        # Target scripts/test so packages/coding-agent/examples is not double-traversed.
        targets=("packages/coding-agent/scripts/test" "packages/evals")
        ;;
    ci-rest)
        for manifest in packages/*/package.blood; do
            package=${manifest%/package.blood}
            case "$package" in
                packages/schema|packages/telemetry|packages/env|packages/ai|packages/mcp|packages/agent|packages/tui|packages/coding-agent|packages/evals)
                    continue
                    ;;
            esac
            targets+=("$package")
        done
        ;;
    *) echo "Unknown test suite: $suite" >&2; exit 2 ;;
esac
exec blood test "${targets[@]}" "$@"
