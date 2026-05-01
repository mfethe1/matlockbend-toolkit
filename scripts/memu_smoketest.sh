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
  local headers=/tmp/memu_probe.headers
  local code request_id payload_hash response_time_ms
  local payload=""
  local attempts=0
  local max_retries="${MEMU_429_RETRIES:-1}"
  local base_delay=2

  if [ "${header_cmd[0]:-}" = "--no-body" ]; then
    payload=""
    while :; do
      attempts=$((attempts + 1))
      local http_meta
      http_meta="$(curl -sS -D "$headers" -o "$out" -w "%{http_code} %{time_total}" -m 20 "${header_cmd[@]:1}" "$url" || true)"
      code="$(awk '{print $1}' <<<"$http_meta")"
      response_time_ms="$(awk '{print $2}' <<<"$http_meta")"
      if [ "$code" != "429" ] || [ $attempts -gt $max_retries ]; then
        break
      fi
      echo "[retry] $method $url returned 429 (attempt $attempts/$max_retries), retrying after ${base_delay}s"
      sleep $base_delay
      base_delay=$((base_delay * 2))
    done
  else
    payload="${header_cmd[0]}"
    while :; do
      attempts=$((attempts + 1))
      local http_meta
      http_meta="$(curl -sS -D "$headers" -o "$out" -w "%{http_code} %{time_total}" -m 20 -H 'Content-Type: application/json' -d "$payload" "${header_cmd[@]:1}" "$url" || true)"
      code="$(awk '{print $1}' <<<"$http_meta")"
      response_time_ms="$(awk '{print $2}' <<<"$http_meta")"
      if [ "$code" != "429" ] || [ $attempts -gt $max_retries ]; then
        break
      fi
      echo "[retry] $method $url returned 429 (attempt $attempts/$max_retries), retrying after ${base_delay}s"
      sleep $base_delay
      base_delay=$((base_delay * 2))
    done
  fi

  request_id="$(tr -d '\r' < "$headers" | grep -i '^x-request-id:' | head -1 | sed 's/^x-request-id:[[:space:]]*//I' || true)"
  if [ "$payload" != "" ]; then
    if command -v sha256sum >/dev/null 2>&1; then
      payload_hash=$(printf '%s' "$payload" | sha256sum | awk '{print $1}')
    elif command -v shasum >/dev/null 2>&1; then
      payload_hash=$(printf '%s' "$payload" | shasum -a 256 | awk '{print $1}')
    else
      payload_hash="no_sha_tool"
    fi
  else
    payload_hash=""
  fi
  response_time_ms=$(awk "BEGIN{printf \"%.0f\", ($response_time_ms*1000)}")
  printf "%s %s => status=%s time_ms=%s request_id=%s payload_hash=%s\n" "$method" "$url" "$code" "${response_time_ms:-0}" "${request_id:-unknown}" "${payload_hash:-none}" >&2
  python3 - <<'PY' "$out" >&2
from pathlib import Path
import sys
text = Path(sys.argv[1]).read_text(errors='replace')
text = text[:500]
print(text)
PY
  echo >&2
  printf '%s' "$code"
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

  local primary_header="X-API-Key: $API_KEY"
  local fallback_header="X-MemU-Key: $API_KEY"
  if [[ "$path" == *"/memu/"* ]]; then
    primary_header="$fallback_header"
    fallback_header="X-API-Key: $API_KEY"
  fi

  local code
  if [ -z "$body" ]; then
    code=$(http_call "$method" "$BASE_URL$path" --no-body -H "$primary_header")
  else
    code=$(http_call "$method" "$BASE_URL$path" "$body" -H "$primary_header")
  fi

  if [ "$code" = "401" ]; then
    echo "[retry-auth] $method $path with secondary auth header to disambiguate header mismatch vs key failure"
    if [ -z "$body" ]; then
      code=$(http_call "$method" "$BASE_URL$path" --no-body -H "$fallback_header")
    else
      code=$(http_call "$method" "$BASE_URL$path" "$body" -H "$fallback_header")
    fi
  fi

  printf '%s' "$code"
}

probe_recall_routes() {
  local query="smoke test"
  local encoded_query="smoke%20test"
  local root_get_code api_get_code api_post_code

  echo "[2b] retrieval (/search/recall)"
  root_get_code=$(probe_authed "/search/recall?query=${encoded_query}&limit=1" "GET" "")
  api_get_code=$(probe_authed "/api/v1/memu/search/recall?query=${encoded_query}&limit=1" "GET" "")
  api_post_code=$(probe_authed "/api/v1/memu/search/recall" "POST" "{\"query\":\"${query}\",\"limit\":1}")

  if [ "$root_get_code" = "404" ] && [ "$api_get_code" = "404" ] && [ "$api_post_code" = "404" ]; then
    echo "ALERT: all recall routes returned 404. Retrieval regression is real; fallback search-text may still work, but heartbeat recall verification is failing."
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
probe_authed "/api/v1/memu/recent" "GET" ""

# Modern search endpoint requires embedding
# Using python one-liner to generate dummy 1536-dim vector if needed, or just rely on search-text
# probe_authed "/api/v1/memu/search" "POST" "{\"query_embedding\":$EMBED1536,\"k\":5}"

# Text-based search (preferred for smoke tests)
probe_authed "/api/v1/memu/search-text" "POST" '{"query":"smoke test","k":5}'
probe_recall_routes

# Legacy route removed (was 404)
# probe_authed "/api/v1/memu/store/search" "POST" '{"query":"smoke test","k":5}'

probe_authed "/api/v1/memu/recent" "GET" ""
probe_authed "/api/v1/memu/add" "POST" '{"content":"memu smoke test placeholder","metadata":{"agent_id":"smoke_test"}}'

echo "[3] notes"
echo "- If you get 401 on /api/v1/memu/health and /api/v1/memu/memories, rotate the memU API key and update ~/.openclaw/secrets/memu_api_key or MEMU_API_KEY."
echo "- If you see 500/429 bursts, confirm gateway and middleware settings in production and rerun with 10-15s backoff."
