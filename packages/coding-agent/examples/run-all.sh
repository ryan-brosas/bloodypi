#!/usr/bin/env bash
# Checks and runs every Blood SDK example, rpc_client, all 3 Lua bloodmode scripts, and the 4 existing samples.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$ROOT"

export TMPDIR=/var/tmp
BIN=${BLOODYPI_BIN:-./bloodypi}
if [[ ! -x "$BIN" ]]; then
  echo "missing executable BLOODYPI_BIN=$BIN" >&2
  exit 1
fi
BIN="$(cd "$(dirname "$BIN")" && pwd)/$(basename "$BIN")"
export BLOODYPI_BIN="$BIN"

DB=$(mktemp -d /var/tmp/blood-examples-XXXX)
FIX=$(mktemp -d /var/tmp/bloodypi-lua-fix-XXXX)
STATE=$(mktemp -d /var/tmp/bloodypi-lua-st-XXXX)
trap 'rm -rf "$DB" "$FIX" "$STATE"' EXIT

echo "=== blood check packages/coding-agent/examples ==="
blood --db "$DB" check packages/coding-agent/examples

SDK_ENTRIES=(
  sdk_01_minimal
  sdk_02_custom_model
  sdk_03_custom_prompt
  sdk_04_skills
  sdk_05_tools
  sdk_06_extensions
  sdk_07_context_files
  sdk_08_prompt_templates
  sdk_09_api_keys_and_oauth
  sdk_10_settings
  sdk_11_sessions
  sdk_12_full_control
  sdk_13_session_runtime
  sdk_14_bloodmode_mcp
  rpc_client
)

for entry in "${SDK_ENTRIES[@]}"; do
  echo "=== run pi_coding_agent_examples.${entry}.main ==="
  blood --db "$DB" run "pi_coding_agent_examples.${entry}.main"
done

printf 'AUDIT_TAG: alpha\nstatus=DRAFT\n' > "$FIX/alpha.txt"
printf 'AUDIT_TAG: beta\nstatus=DRAFT\n' > "$FIX/beta.txt"
printf 'status=FINAL\n' > "$FIX/gamma.txt"

for script in 01_repo_audit.lua 02_batch_transform.lua 03_branch_checkpoint.lua; do
  echo "=== bloodmode ${script} ==="
  BODY=$(cat "packages/coding-agent/examples/bloodmode/${script}")
  (cd "$FIX" && "$BIN" bloodmode eval "$BODY" --state-dir "$STATE")
done
grep -q 'status=READY' "$FIX/alpha.txt"
grep -q 'status=READY' "$FIX/beta.txt"
grep -q 'transformed=2' "$FIX/transform-manifest.txt"

echo "=== 01-config-validation.blood ==="
blood --db "$DB" run packages/coding-agent/examples/01-config-validation.blood

for sh_ex in 02-rpc-client.sh 03-bloodmode-script.sh 04-schemas-and-export.sh; do
  echo "=== ${sh_ex} ==="
  "packages/coding-agent/examples/${sh_ex}"
done

echo "all examples passed"
