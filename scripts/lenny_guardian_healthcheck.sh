#!/usr/bin/env bash
set -euo pipefail

BASE_URL="https://api-production-86f5.up.railway.app"
MEMU_KEY="${MEMU_API_KEY:-}"

if [[ -z "$MEMU_KEY" ]]; then
  echo "ERROR: MEMU_API_KEY is required" >&2
  exit 1
fi

echo "== cron anomalies =="
cron list | rg "consecutiveErrors|Status|running|ok" >/dev/null
cron list | awk 'NR==1 || /running|ok/'

echo "== backend ready =="
curl -fsS "$BASE_URL/ready" | jq '{status,checks}'

payload='{"query":"healthcheck","limit":1}'

echo "== memu search =="
curl -fsS -X POST "$BASE_URL/api/v1/memu/search" \
  -H "content-type: application/json" \
  -H "X-MemU-Key: $MEMU_KEY" \
  -d "$payload" | jq '{ok,count}'

echo "== memu search-text =="
curl -fsS -X POST "$BASE_URL/api/v1/memu/search-text" \
  -H "content-type: application/json" \
  -H "X-MemU-Key: $MEMU_KEY" \
  -d "$payload" | jq '{ok,count}'

echo "== memu add =="
ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
add_payload=$(jq -nc --arg c "lenny_guardian_healthcheck $ts" '{content:$c,metadata:{source:"scripts/lenny_guardian_healthcheck.sh",type:"healthcheck"}}')
curl -fsS -X POST "$BASE_URL/api/v1/memu/add" \
  -H "content-type: application/json" \
  -H "X-MemU-Key: $MEMU_KEY" \
  -d "$add_payload" | jq '{ok,id}'

echo "== recent gateway errors =="
tail -n 120 ~/.openclaw/logs/gateway.err.log | rg -i "error|invalid config|failed" | tail -n 10 || true

echo "healthcheck: OK"