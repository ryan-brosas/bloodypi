#!/usr/bin/env bash
# Drives ./bloodypi in RPC mode over NDJSON: state, session name, bash, and stats.
# Run: packages/coding-agent/examples/02-rpc-client.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
BIN=${BLOODYPI_BIN:-./bloodypi}
AGENT_DIR=$(mktemp -d /var/tmp/bloodypi-rpc-XXXX)
trap 'rm -rf "$AGENT_DIR"' EXIT

printf '%s\n' \
  '{"id":"1","type":"get_state"}' \
  '{"id":"2","type":"set_session_name","name":"rpc-example"}' \
  '{"id":"3","type":"bash","command":"echo hello-from-rpc"}' \
  '{"id":"4","type":"get_session_stats"}' |
  "$BIN" --mode rpc --no-session --no-mcp --agent-dir "$AGENT_DIR" |
  python3 -c '
import json, sys
seen = {}
for line in sys.stdin:
    msg = json.loads(line)
    if msg.get("type") == "response":
        seen[msg["id"]] = msg
        print(msg["id"], msg["command"], "ok" if msg.get("success") else "FAILED")
assert set(seen) == {"1", "2", "3", "4"}, seen.keys()
assert all(m.get("success") for m in seen.values())
assert "hello-from-rpc" in json.dumps(seen["3"])
'
