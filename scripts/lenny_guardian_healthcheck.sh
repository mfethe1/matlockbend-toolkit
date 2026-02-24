#!/usr/bin/env bash
set -euo pipefail

BASE_URL="https://api-production-86f5.up.railway.app"
WORKSPACE="/Users/mfethe/openclaw-shared/workspace"
SECRETS_FILE="$WORKSPACE/SECRETS.md"

get_memu_key() {
  if [[ -n "${MEMU_API_KEY:-}" ]]; then
    echo "$MEMU_API_KEY"
    return 0
  fi
  if [[ -f "$SECRETS_FILE" ]]; then
    local key
    key=$(grep -E '^- \*\*memU API Key:\*\*' "$SECRETS_FILE" | sed -E 's/.*`([^`]+)`.*/\1/' || true)
    if [[ -n "$key" ]]; then
      echo "$key"
      return 0
    fi
  fi
  return 1
}

MEMU_KEY="$(get_memu_key || true)"
if [[ -z "$MEMU_KEY" ]]; then
  echo "ERROR: MEMU_API_KEY missing and no fallback in SECRETS.md" >&2
  exit 1
fi

echo "== cron anomalies =="
CRON_JSON_RAW=$(cron list --json)
CRON_JSON=$(printf '%s\n' "$CRON_JSON_RAW" | sed -n '/^{/,$p')
printf '%s\n' "$CRON_JSON" | jq -r '
  [.jobs[]
   | {name, status:(.state.lastStatus // "unknown"), consecutiveErrors:(.state.consecutiveErrors // 0)}
   | select((.consecutiveErrors > 0) or (.status == "error") or (.status == "degraded"))
   | "- \(.name) status=\(.status) consecutiveErrors=\(.consecutiveErrors)"]
  | if length==0 then "none" else .[] end'

echo "== backend ready =="
READY_JSON=$(curl -fsS "$BASE_URL/ready")
printf '%s\n' "$READY_JSON" | jq '{status,checks}'
printf '%s\n' "$READY_JSON" | jq -e '.checks | to_entries | map(select(.value != "healthy")) | length == 0' >/dev/null || \
  echo "WARN: non-healthy checks present"

payload='{"query":"healthcheck","limit":1}'

check_memu() {
  local endpoint="$1"
  local body="$2"
  local out code
  out=$(mktemp)
  code=$(curl -sS -o "$out" -w '%{http_code}' -X POST "$BASE_URL/api/v1/memu/$endpoint" \
    -H "content-type: application/json" \
    -H "X-MemU-Key: $MEMU_KEY" \
    -d "$body")
  if [[ "$code" != "200" ]]; then
    echo "ERROR: memu/$endpoint HTTP $code"
    cat "$out"
    rm -f "$out"
    return 1
  fi
  jq '{ok,count,id}' "$out" 2>/dev/null || cat "$out"
  rm -f "$out"
}

echo "== memu search =="
check_memu "search" "$payload"

echo "== memu search-text =="
check_memu "search-text" "$payload"

echo "== memu add =="
ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
add_payload=$(jq -nc --arg c "lenny_guardian_healthcheck $ts" '{agent:"lenny",content:$c,metadata:{source:"scripts/lenny_guardian_healthcheck.sh",type:"healthcheck"}}')
check_memu "add" "$add_payload"

echo "== recent gateway errors (last 200 lines) =="
LOG_FILE="$HOME/.openclaw/logs/gateway.err.log"
if [[ -f "$LOG_FILE" ]]; then
  tail -n 200 "$LOG_FILE" | rg -i "error|failed|timeout|insufficient_quota|authentication_error" | tail -n 15 || true
else
  echo "no gateway.err.log"
fi

echo "healthcheck: OK"