#!/bin/bash
set -euo pipefail

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
API_KEY="${MEMU_API_KEY:-}"

if [ -z "$API_KEY" ]; then
  echo "MEMU_API_KEY is required" >&2
  exit 2
fi

hdr=(-H "X-API-Key: $API_KEY")

echo "== memU smoke test =="
echo "BASE_URL=$BASE_URL"

echo "\n[1/4] GET /api/v1/memu/health"
code=$(curl -sS -o /tmp/memu_health.json -w "%{http_code}" "${hdr[@]}" "$BASE_URL/api/v1/memu/health" || true)
echo "status_code=$code"
cat /tmp/memu_health.json; echo

payload=$(cat <<'JSON'
{"text":"memu_smoketest","tags":["smoketest"],"source":"memu_smoketest.sh","metadata":{"ts":"TS_REPLACEME"}}
JSON
)
payload=${payload/TS_REPLACEME/$(date -Is)}

echo "\n[2/4] POST /api/v1/memu/store"
code=$(curl -sS -o /tmp/memu_store.json -w "%{http_code}" "${hdr[@]}" -H 'Content-Type: application/json' -d "$payload" "$BASE_URL/api/v1/memu/store" || true)
echo "status_code=$code"
cat /tmp/memu_store.json; echo

echo "\n[3/4] POST /api/v1/memu/search"
search=$(cat <<'JSON'
{"query":"memu_smoketest","limit":5}
JSON
)
code=$(curl -sS -o /tmp/memu_search.json -w "%{http_code}" "${hdr[@]}" -H 'Content-Type: application/json' -d "$search" "$BASE_URL/api/v1/memu/search" || true)
echo "status_code=$code"
cat /tmp/memu_search.json; echo

echo "\n[4/4] Summary"
echo "health=$code (see outputs above)"

echo "\nNOTE: This script intentionally does not assume response schemas. It only records HTTP status codes + bodies." 
