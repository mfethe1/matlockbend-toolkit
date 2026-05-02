#!/usr/bin/env bash
set -euo pipefail

BASE_URL="https://api-production-86f5.up.railway.app"
WORKSPACE="/Users/mfethe/openclaw-shared/workspace"
SECRETS_FILE="$WORKSPACE/SECRETS.md"
LOCAL_MEMU_KEY_FILE="$HOME/.openclaw/secrets/memu_api_key"

get_railway_memu_key() {
  if ! command -v railway >/dev/null 2>&1; then
    return 1
  fi
  railway variables --service api --json 2>/dev/null \
    | python3 -c 'import json,sys; d=json.load(sys.stdin); print((d.get("MEMU_API_KEY") or d.get("MEMU_SHARED_SECRET") or "").strip())' \
    2>/dev/null || true
}

key_is_valid() {
  local key="$1"
  [[ -n "$key" ]] || return 1
  local code
  code=$(curl -sS -m 8 -o /dev/null -w '%{http_code}' "$BASE_URL/api/v1/memu/health" -H "X-API-Key: $key" || true)
  [[ "$code" == "200" ]]
}

get_memu_key() {
  local key=""

  if [[ -n "${MEMU_API_KEY:-}" ]]; then
    key="$MEMU_API_KEY"
    if key_is_valid "$key"; then
      echo "$key"
      return 0
    fi
  fi

  if [[ -f "$LOCAL_MEMU_KEY_FILE" ]]; then
    key=$(tr -d '\r\n' < "$LOCAL_MEMU_KEY_FILE" || true)
    if [[ -n "$key" ]] && key_is_valid "$key"; then
      echo "$key"
      return 0
    fi
  fi

  if [[ -f "$SECRETS_FILE" ]]; then
    key=$(grep -E '^- \*\*memU API Key:\*\*' "$SECRETS_FILE" | sed -E 's/.*`([^`]+)`.*/\1/' || true)
    if [[ -n "$key" ]] && key_is_valid "$key"; then
      echo "$key"
      return 0
    fi
  fi

  key="$(get_railway_memu_key)"
  if [[ -n "$key" ]] && key_is_valid "$key"; then
    echo "$key"
    return 0
  fi

  return 1
}

MEMU_KEY="$(get_memu_key || true)"
if [[ -z "$MEMU_KEY" ]]; then
  echo "ERROR: MEMU_API_KEY missing/invalid and Railway fallback unavailable" >&2
  exit 1
fi

echo "== cron anomalies =="
CRON_JSON_RAW=$(openclaw cron list --json)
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
NON_HEALTHY_COUNT=$(printf '%s\n' "$READY_JSON" | jq '[.checks | to_entries[] | select(.value != "healthy")] | length')
if [[ "$NON_HEALTHY_COUNT" != "0" ]]; then
  echo "WARN: non-healthy checks present count=$NON_HEALTHY_COUNT"
fi

payload='{"query":"healthcheck","limit":1}'

check_memu() {
  local endpoint="$1"
  local body="$2"
  local success=''
  local headers=("X-MemU-Key" "X-API-Key")

  for hdr in "${headers[@]}"; do
    local attempt=1
    while [[ $attempt -le 3 ]]; do
      local out code
      out=$(mktemp)
      code=$(curl -sS -o "$out" -w '%{http_code}' -X POST "$BASE_URL/api/v1/memu/$endpoint" \
        -H "content-type: application/json" \
        -H "$hdr: $MEMU_KEY" \
        -d "$body" || true)

      if [[ "$code" =~ ^(200|201)$ ]]; then
        if jq -e '.ok == true' "$out" >/dev/null 2>&1; then
          jq '{ok,count,id}' "$out" 2>/dev/null || cat "$out"
          rm -f "$out"
          return 0
        fi
      fi

      if [[ "$code" =~ ^(429|500|502|503|504)$ ]]; then
        sleep $((attempt * 2))
        rm -f "$out"
        ((attempt++))
        continue
      fi

      if rg -qi 'invalid.*(memu|api).*key|authentication_error' "$out" 2>/dev/null; then
        rm -f "$out"
        break
      fi

      echo "ERROR: memu/$endpoint HTTP $code via $hdr"
      cat "$out"
      rm -f "$out"
      success='no'
      break
    done
  done

  [[ "$success" == "no" ]] && return 1
  echo "ERROR: memu/$endpoint failed after retries + header fallback"
  return 1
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