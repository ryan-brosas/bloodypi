#!/usr/bin/env bash
set -euo pipefail

prefix="${PREFIX:-$HOME/.local/bin}"
target="${prefix}/bloodypi"

blood build pi_coding_agent.main --release -o ./bloodypi

if command -v strip >/dev/null 2>&1; then
    strip ./bloodypi
fi

mkdir -p "${prefix}"
install -m 0755 ./bloodypi "${target}"

"${target}" --doctor
