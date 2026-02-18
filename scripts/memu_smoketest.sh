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

# memU upstream contract (see memu-oss/README.md + memu/api.py):
#   GET  /health
#   POST /memories
#   POST /search
#   POST /chat
# Some deployments may be reverse-proxied behind a prefix like /api/v1/memu.
# This smoketest tries both and reports which contract is live.

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
CONTENT="memu_smoketest ${STAMP}"
CREATE_BODY=$(printf '{"content":%q,"memory_type":"fact","agent_id":"smoketest","metadata":{"topic":"memu","scope":"ops","stamp":%q}}' "$CONTENT" "$STAMP")
SEARCH_BODY=$(printf '{"query":%q,"limit":3}' "${CONTENT}")

try_contract() {
  local prefix="$1"  # "" or "/api/v1/memu"
  echo "\n== contract prefix: ${prefix:-/} =="

  probe GET "${prefix}/health"
  probe POST "${prefix}/memories" "$CREATE_BODY"
  probe POST "${prefix}/search" "$SEARCH_BODY"
  # /chat requires LLM keys in some deployments; probe existence only
  probe POST "${prefix}/chat" '{"question":"ping","agent_id":null}'
}

try_contract ""
try_contract "/api/v1/memu"

echo "\nNOTE: Canonical memU endpoints are /health, /memories, /search, /chat (no /store). If prefixed routes work, a proxy/router is rewriting paths."
