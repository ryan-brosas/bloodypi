#!/usr/bin/env bash
# Build or reuse the cached native Blood pi-env daemon binary (`daemon/target/{debug,release}/pi-env`).
# Mirrors upstream-pi/packages/env/scripts/build-daemon.mjs.
# Usage: packages/env/scripts/build-daemon.sh [--release] [--check-hash]
set -euo pipefail

script_dir=$(cd "$(dirname "$0")" && pwd)
pkg_dir=$(cd "$script_dir/.." && pwd)
repo_root=$(cd "$pkg_dir/../.." && pwd)
daemon_dir="$pkg_dir/daemon"

profile="debug"
check_hash_only=0
for arg in "$@"; do
    case "$arg" in
        --release) profile="release" ;;
        --check-hash) check_hash_only=1 ;;
        -h|--help)
            echo "usage: $0 [--release] [--check-hash]"
            exit 0
            ;;
        *)
            echo "build-daemon.sh: unknown argument: $arg" >&2
            exit 2
            ;;
    esac
done

platform_arch=$(uname -sm)
case "$platform_arch" in
    MINGW*|MSYS*|CYGWIN*|Windows*) binary_name="pi-env.exe" ;;
    *) binary_name="pi-env" ;;
esac

sha256_cmd() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum | cut -d' ' -f1
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 | cut -d' ' -f1
    elif command -v openssl >/dev/null 2>&1; then
        openssl dgst -sha256 | sed 's/.*= //'
    else
        echo "build-daemon.sh: need sha256sum, shasum, or openssl" >&2
        exit 1
    fi
}

cache_root() {
    if [[ -n ${PI_ENV_DAEMON_CACHE:-} ]]; then
        printf '%s\n' "$PI_ENV_DAEMON_CACHE"
        return
    fi
    case "$platform_arch" in
        Darwin*) printf '%s\n' "$HOME/Library/Caches/pi-env-daemon" ;;
        *) printf '%s\n' "${XDG_CACHE_HOME:-$HOME/.cache}/pi-env-daemon" ;;
    esac
}

compute_hash() {
    local blood_ver
    blood_ver=$(blood --version)
    {
        printf '%s\n' "$platform_arch"
        printf '%s\n' "$profile"
        printf '%s\n' "$blood_ver"
        {
            if [[ -f "$pkg_dir/package.blood" ]]; then
                printf '%s\n' "packages/env/package.blood"
            fi
            if [[ -d "$pkg_dir/src" ]]; then
                find "$pkg_dir/src" -type f -name '*.blood' | sed "s|^$repo_root/||"
            fi
            if [[ -f "$daemon_dir/package.blood" ]]; then
                printf '%s\n' "packages/env/daemon/package.blood"
            fi
            if [[ -f "$daemon_dir/package.lock" ]]; then
                printf '%s\n' "packages/env/daemon/package.lock"
            fi
            if [[ -d "$daemon_dir/src" ]]; then
                find "$daemon_dir/src" -type f -name '*.blood' | sed "s|^$repo_root/||"
            fi
        } | LC_ALL=C sort | while IFS= read -r rel; do
            printf '%s\n' "$rel"
            cat "$repo_root/$rel"
        done
    } | sha256_cmd | cut -c1-32
}

hash=$(compute_hash)
cache_dir=$(cache_root)
cached_bin="$cache_dir/$hash/$binary_name"
out_bin="$daemon_dir/target/$profile/$binary_name"

if [[ $check_hash_only -eq 1 ]]; then
    printf 'hash=%s\ncache=%s\noutput=%s\n' "$hash" "$cached_bin" "$out_bin"
    exit 0
fi

if [[ ! -f "$daemon_dir/package.blood" ]]; then
    echo "build-daemon.sh: packages/env/daemon/package.blood does not exist yet (Phase 1 has not created packages/env/daemon/)." >&2
    exit 1
fi

place() {
    local src="$1"
    local dst="$2"
    local dst_dir
    dst_dir=$(dirname "$dst")
    mkdir -p "$dst_dir"
    local tmp="$dst.$$.tmp"
    cp "$src" "$tmp"
    chmod 755 "$tmp"
    mv -f "$tmp" "$dst"
}

if [[ -f "$cached_bin" ]]; then
    place "$cached_bin" "$out_bin"
    echo "pi-env daemon: reused cached build ($cached_bin)"
    exit 0
fi

export TMPDIR="${TMPDIR:-/var/tmp}"
db=$(mktemp -d "$TMPDIR/pi-env-daemon-db-XXXXXX")
trap 'rm -rf -- "$db"' EXIT

mkdir -p "$(dirname "$out_bin")"
build_tmp="$out_bin.$$.build"
trap 'rm -rf -- "$db" "$build_tmp"' EXIT

build_args=(--db "$db" build pi_env_daemon.main.main -o "$build_tmp")
if [[ $profile == "release" ]]; then
    build_args+=(--release)
else
    build_args+=(--dev)
fi

(cd "$daemon_dir" && blood "${build_args[@]}")
chmod 755 "$build_tmp"
mv -f "$build_tmp" "$out_bin"
place "$out_bin" "$cached_bin"
echo "pi-env daemon: built and cached ($cached_bin)"
