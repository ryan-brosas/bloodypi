#!/usr/bin/env bash
#
# Move stray flat *.jsonl session files from the agent dir into
# <agent_dir>/sessions/--<encoded-cwd>--/, using "cwd" from each file's first
# line. Existing targets are never overwritten.
#
# Usage: migrate-sessions.sh [--agent-dir DIR] [--dry-run]
# Agent dir: --agent-dir, else $BLOODYPI_AGENT_DIR, else $HOME/.bloodypi/agent.

set -euo pipefail

AGENT_DIR="${BLOODYPI_AGENT_DIR:-$HOME/.bloodypi/agent}"
DRY_RUN=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dry-run) DRY_RUN=true ;;
        --agent-dir)
            [[ $# -ge 2 ]] || { echo "--agent-dir needs a value" >&2; exit 2; }
            AGENT_DIR="$2"
            shift
            ;;
        *) echo "Usage: migrate-sessions.sh [--agent-dir DIR] [--dry-run]" >&2; exit 2 ;;
    esac
    shift
done

if [[ "$DRY_RUN" == true ]]; then
    echo "Dry run mode - no files will be moved"
    echo
fi

shopt -s nullglob
files=("$AGENT_DIR"/*.jsonl)
shopt -u nullglob

if [[ ${#files[@]} -eq 0 ]]; then
    echo "No session files found in $AGENT_DIR"
    exit 0
fi

echo "Found ${#files[@]} session file(s) to migrate"
echo

# Prints the cwd of a session header line; exits 1 on invalid JSON, 2 when absent.
extract_cwd() {
    python3 -c '
import json, sys
try:
    cwd = json.loads(sys.stdin.readline()).get("cwd")
except (ValueError, AttributeError):
    sys.exit(1)
if not isinstance(cwd, str) or not cwd:
    sys.exit(2)
print(cwd)
'
}

migrated=0
skipped=0

for file in "${files[@]}"; do
    filename=$(basename "$file")

    rc=0
    cwd=$(head -n 1 "$file" 2>/dev/null | extract_cwd 2>/dev/null) || rc=$?
    if [[ $rc -eq 2 ]]; then
        echo "SKIP: $filename - no cwd in session header"
        skipped=$((skipped + 1))
        continue
    elif [[ $rc -ne 0 ]]; then
        echo "SKIP: $filename - invalid JSON"
        skipped=$((skipped + 1))
        continue
    fi

    # Encode cwd: remove leading slash, replace / : \ with -, wrap with --.
    encoded="${cwd#/}"
    encoded="${encoded//[\/:\\]/-}"
    target_dir="$AGENT_DIR/sessions/--${encoded}--"
    target_file="$target_dir/$filename"

    if [[ -e "$target_file" ]]; then
        echo "SKIP: $filename - target already exists"
        skipped=$((skipped + 1))
        continue
    fi

    echo "MIGRATE: $filename"
    echo "    cwd: $cwd"
    echo "    to:  $target_dir/"

    if [[ "$DRY_RUN" == false ]]; then
        mkdir -p "$target_dir"
        mv -n "$file" "$target_file"
    fi

    migrated=$((migrated + 1))
    echo
done

echo "---"
echo "Migrated: $migrated"
echo "Skipped:  $skipped"

if [[ "$DRY_RUN" == true && $migrated -gt 0 ]]; then
    echo
    echo "Run without --dry-run to perform the migration"
fi
