#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
SECRETS_FILE="${SECRETS_FILE:-/Users/mfethe/openclaw-shared/workspace/SECRETS.md}"

KEY="${MEMU_API_KEY:-}"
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
  local endpoint="$1" data="$2"
  curl -sS -o /tmp/memu_${endpoint}.json -w "%{http_code}" \
    -X POST "$BASE_URL/api/v1/memu/$endpoint" \
    -H 'content-type: application/json' \
    -H "X-MemU-Key: $KEY" \
    -d "$data"
}

c1=$(post_code search '{"query":"healthcheck","k":1}')
c2=$(post_code search-text '{"query":"healthcheck","k":1}')
c3=$(post_code add '{"content":"lenny smoke probe","metadata":{"source":"lenny-smoke"}}')

echo "search:$c1 search-text:$c2 add:$c3"

if [ "$c1" != "200" ] || [ "$c2" != "200" ] || { [ "$c3" != "200" ] && [ "$c3" != "201" ]; }; then
  echo "ERROR: memu endpoint failure" >&2
  exit 1
fi
