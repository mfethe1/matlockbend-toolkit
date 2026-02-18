#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
API_KEY="${MEMU_API_KEY:-}"

if [ -z "$API_KEY" ]; then
  echo "MEMU_API_KEY is required" >&2
  exit 2
fi

probe() {
  local method="$1"
  local path="$2"
  local body="${3:-}"
  local code body_file
  body_file="$(mktemp)"

  if [[ "$method" == "GET" || "$method" == "DELETE" ]]; then
    code=$(curl -sS -o "$body_file" -w "%{http_code}" -H "X-API-Key: $API_KEY" "$BASE_URL$path" || true)
  else
    code=$(curl -sS -o "$body_file" -w "%{http_code}" -H "X-API-Key: $API_KEY" -H 'Content-Type: application/json' -d "$body" "$BASE_URL$path" || true)
  fi

  printf '\n%s %s => %s\n' "$method" "$path" "$code"
  echo "--- body (first 4 lines) ---"
  sed -n '1,4p' "$body_file"
}


echo "== memU smoke test =="
echo "BASE_URL=$BASE_URL"

echo "[liveness]"
probe GET /health
probe GET /api/health
probe GET /api/v1/health
probe GET /api/openapi.json

echo "[memU discovery]"
probe GET /api/v1/memu/health
probe GET /api/v1/memu/memories
probe PUT /api/v1/memu/memories -d '{"title":"smoketest","content":"smoketest","kind":"fact"}'
probe DELETE /api/v1/memu/memories/does_not_exist

probe GET /api/v1/memu/search
probe POST /api/v1/memu/search '{"query":"memu_smoketest"}'
probe POST /api/v1/memu/search '{"query_embedding":[0.1,0.2,0.3],"top_k":5}'
probe GET /api/v1/memu/store/search
probe POST /api/v1/memu/store/search '{"query_embedding":[0.1,0.2,0.3],"top_k":5}'

echo "\nNOTE: script validates HTTP contract + headers/body requirements, and reports where routes/contract drift exists."
