#!/usr/bin/env bash
# Verify that the four Pi suites partition Blood's workspace discovery.
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT

for suite in all coding-agent durable chord other; do
    if ! scripts/test-suite.sh "$suite" --list > "$tmp/$suite.out" 2>&1; then
        cat "$tmp/$suite.out" >&2
        exit 1
    fi
    sed -n 's/ (depth 0, Direct)$//p' "$tmp/$suite.out" | sort > "$tmp/$suite"
    count=$(wc -l < "$tmp/$suite")
    if (( count == 0 )) || ! grep -q "^ok listed=$count picked=$count " "$tmp/$suite.out"; then
        echo "Unexpected Blood test discovery for $suite ($count direct tests)" >&2
        tail -1 "$tmp/$suite.out" >&2
        exit 1
    fi
    echo "$suite $count"
done

# Keep duplicates in the combined list so the diff also catches overlapping suites.
sort "$tmp"/{coding-agent,durable,chord,other} > "$tmp/groups"
diff -u "$tmp/all" "$tmp/groups"
