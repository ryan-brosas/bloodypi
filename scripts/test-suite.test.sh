#!/usr/bin/env bash
# Verify that Pi's four suites and the three CI release shards partition Blood's workspace discovery.
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT

for suite in all coding-agent durable chord other ci-core ci-coding-agent ci-rest; do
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

# Every workspace package's tests must live in its test-only scripts/test batch (runtime-only src/).
for package in schema telemetry env ai mcp agent tui durable chord jobs repomap bloodmode review evals; do
    blood test "packages/$package/scripts/test" --list > "$tmp/$package.out"
    sed -n 's/ (depth 0, Direct)$//p' "$tmp/$package.out" | sort > "$tmp/$package"
    grep "^pi_${package}\." "$tmp/all" > "$tmp/$package-workspace"
    diff -u "$tmp/$package-workspace" "$tmp/$package"
done

# Keep duplicates in the combined lists so the diffs also catch overlapping suites or shards.
sort "$tmp"/{coding-agent,durable,chord,other} > "$tmp/groups"
diff -u "$tmp/all" "$tmp/groups"
sort "$tmp"/{ci-core,ci-coding-agent,ci-rest} > "$tmp/ci-shards"
diff -u "$tmp/all" "$tmp/ci-shards"
