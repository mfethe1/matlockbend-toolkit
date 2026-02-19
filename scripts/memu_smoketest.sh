#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
API_KEY="${MEMU_API_KEY:-}"

if [ -z "$API_KEY" ] && [ -f "$HOME/.openclaw/secrets/memu_api_key" ]; then
  API_KEY="$(tr -d '\n' < "$HOME/.openclaw/secrets/memu_api_key")"
fi

EMBED1536="$(python3 -c "print('[' + ','.join(['0.1']*1536) + ']')")"


http_call() {
  local method="$1" url="$2"
  shift 2
  local header_cmd=("$@")
  local out=/tmp/memu_probe.json
  local code

  if [ "${header_cmd[0]:-}" = "--no-body" ]; then
    code=$(curl -sS -o "$out" -w "%{http_code}" -m 20 "${header_cmd[@]:1}" "$url" || true)
  else
    code=$(curl -sS -o "$out" -w "%{http_code}" -m 20 -H 'Content-Type: application/json' -d "${header_cmd[0]}" "${header_cmd[@]:1}" "$url" || true)
  fi

  printf "%s %s => %s\n" "$method" "$url" "$code"
  sed -n '1,3p' "$out" || true
  echo
}

probe_unauthed() {
  # Optional second arg kept for backward compatibility; ignore payload for GET liveness probes.
  http_call "GET" "$BASE_URL$1" --no-body
}

probe_authed() {
  local path="$1" method="$2" body="$3"
  if [ -z "$API_KEY" ]; then
    echo "SKIP (no API key): $method $path"
    return
  fi

  if [ -z "$body" ]; then
    http_call "$method" "$BASE_URL$path" --no-body -H "X-API-Key: $API_KEY"
  else
    http_call "$method" "$BASE_URL$path" "$body" -H "X-API-Key: $API_KEY"
  fi
}

echo "== memU smoke test =="
echo "BASE_URL=$BASE_URL"
if [ -z "$API_KEY" ]; then
  echo "WARN: MEMU_API_KEY not set and ~/.openclaw/secrets/memu_api_key not found. Auth-protected probes will be skipped."
fi

echo "[1] liveness (unauth)"
probe_unauthed "/health" ""
probe_unauthed "/api/health" ""
probe_unauthed "/api/v1/health" ""

echo "[2] memU discovery"
probe_authed "/api/openapi.json" "GET" ""
probe_authed "/api/v1/memu/health" "GET" ""
probe_authed "/api/v1/memu/memories" "GET" ""

probe_authed "/api/v1/memu/search" "POST" '{"query_embedding":[0.1,0.2,0.3],"top_k":5}'
probe_authed "/api/v1/memu/search" "POST" '{"query_embedding":'"$EMBED1536"',"top_k":5,"agent_id":"lenny"}'
probe_authed "/api/v1/memu/store/search" "POST" '{"query_embedding":'"$EMBED1536"',"top_k":5,"agent_id":"lenny"}'
probe_authed "/api/v1/memu/memories" "PUT" '{"content":"memu smoke test placeholder","memory_type":"fact","agent_id":"smoke_test"}'

echo "[3] notes"
echo "- If you get 401 on /api/v1/memu/health and /api/v1/memu/memories, rotate the memU API key and update ~/.openclaw/secrets/memu_api_key or MEMU_API_KEY."
echo "- If you see 500/429 bursts, confirm gateway and middleware settings in production and rerun with 10-15s backoff."
