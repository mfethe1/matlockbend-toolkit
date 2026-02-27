#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
SECRETS_FILE="${SECRETS_FILE:-/Users/mfethe/openclaw-shared/workspace/SECRETS.md}"
MAX_ATTEMPTS="${MEMU_SMOKE_ATTEMPTS:-3}"

KEY="${MEMU_API_KEY:-${MEMU_SHARED_SECRET:-}}"
# Try secrets file on disk first (canonical location)
if [ -z "$KEY" ] && [ -f "$HOME/.openclaw/secrets/memu_api_key" ]; then
  KEY=$(cat "$HOME/.openclaw/secrets/memu_api_key")
fi
if [ -z "$KEY" ] && [ -f "$SECRETS_FILE" ]; then
  KEY=$(grep -Eo 'memu_[A-Za-z0-9_]+' "$SECRETS_FILE" | head -n1 || true)
fi

if [ -z "$KEY" ]; then
  echo "ERROR: missing memu key" >&2
  exit 2
fi

ready_json=$(curl -sS "$BASE_URL/ready")
ready_status=$(printf "%s" "$ready_json" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("status","unknown"))')
worker_status=$(printf "%s" "$ready_json" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("checks",{}).get("worker","unknown"))')

echo "ready:$ready_status worker:$worker_status"

post_code() {
  local endpoint="$1" data="$2" mode="$3" out="/tmp/memu_${endpoint}.json"
  local -a auth_header
  case "$mode" in
    x-memu-key) auth_header=(-H "X-MemU-Key: $KEY") ;;
    x-api-key) auth_header=(-H "X-API-Key: $KEY") ;;
    bearer) auth_header=(-H "Authorization: Bearer $KEY") ;;
    *) echo "000"; return ;;
  esac

  curl -sS -o "$out" -w "%{http_code}" \
    -X POST "$BASE_URL/api/v1/memu/$endpoint" \
    -H 'content-type: application/json' \
    "${auth_header[@]}" \
    -d "$data"
}

check_endpoint_with_fallback() {
  local endpoint="$1" payload="$2" code="000" mode
  for mode in x-memu-key x-api-key bearer; do
    local attempt=1
    while [ "$attempt" -le "$MAX_ATTEMPTS" ]; do
      code=$(post_code "$endpoint" "$payload" "$mode")
      if [ "$code" = "200" ] || { [ "$endpoint" = "add" ] && [ "$code" = "201" ]; }; then
        echo "$endpoint:$code mode:$mode attempts:$attempt"
        return 0
      fi
      sleep 1
      attempt=$((attempt+1))
    done
  done

  echo "$endpoint:$code mode:all_failed attempts:$MAX_ATTEMPTS"
  return 1
}

ok=1
check_endpoint_with_fallback search '{"query":"healthcheck","k":1}' || ok=0
check_endpoint_with_fallback search-text '{"query":"healthcheck","k":1}' || ok=0
check_endpoint_with_fallback add '{"content":"lenny smoke probe","metadata":{"source":"lenny-smoke"}}' || ok=0

if [ "$ok" -ne 1 ]; then
  echo "ERROR: memu endpoint failure" >&2
  exit 1
fi
