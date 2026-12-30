#!/usr/bin/env bash
# Run BloodyPi tests or a supplied command without the user's settings and credentials.
set -euo pipefail
cd "$(dirname "$0")"

root=$(mktemp -d /var/tmp/bloodypi-test.XXXXXXXX)
trap 'rm -rf -- "$root"' EXIT
mkdir -p "$root/home/.config" "$root/tmp" "$root/cache"

# Reuse the compiler's package cache while keeping application caches and test data private.
test_env=(
    "PATH=$PATH" "HOME=$root/home" "USERPROFILE=$root/home"
    "TMPDIR=$root/tmp" "TMP=$root/tmp" "TEMP=$root/tmp"
    "XDG_CONFIG_HOME=$root/home/.config" "XDG_CACHE_HOME=$root/cache"
    "BLOOD_CACHE_DIR=${BLOOD_CACHE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/blood}"
    "BLOOD_DB=$root/db"
    "LANG=C" "LC_ALL=C" "TZ=UTC"
    "GIT_CONFIG_NOSYSTEM=1" "GIT_CONFIG_GLOBAL=/dev/null" "GIT_TERMINAL_PROMPT=0"
    "GIT_EDITOR=true" "GIT_SEQUENCE_EDITOR=true"
    "AWS_EC2_METADATA_DISABLED=true"
)
for key in BLOOD_CC BLOOD_PKG_CACHE BLOOD_STD_STORE BLOOD_JOBS LD_LIBRARY_PATH CI GITHUB_ACTIONS; do
    if [[ -n ${!key:-} ]]; then
        test_env+=("$key=${!key}")
    fi
done

if [[ $# == 0 || $1 == -* ]]; then
    set -- scripts/test-suite.sh all "$@"
fi

# Some container init processes leave terminated jobs visible to kill -0.
if command -v tini >/dev/null; then
    set -- tini -s -- "$@"
elif command -v docker-init >/dev/null; then
    set -- docker-init -s -- "$@"
fi
env -i "${test_env[@]}" "$@"
