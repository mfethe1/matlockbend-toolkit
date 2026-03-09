#!/usr/bin/env bash
set -euo pipefail
BASE="https://api-production-86f5.up.railway.app/api/v1/memu"
KEY="${MEMU_API_KEY:-}"
if [[ -z "$KEY" && -f "$HOME/.openclaw/secrets/memu_api_key" ]]; then
  KEY="$(cat "$HOME/.openclaw/secrets/memu_api_key")"
fi
if [[ -z "$KEY" ]]; then
  echo "ERROR: missing MEMU_API_KEY and ~/.openclaw/secrets/memu_api_key" >&2
  exit 2
fi
hdr=( -H "X-API-Key: $KEY" -H 'Content-Type: application/json' )
search_resp=$(curl -sS -m 20 -X POST "$BASE/search" "${hdr[@]}" -d '{"query":"healthcheck","top_k":2}')
search_text_resp=$(curl -sS -m 20 -X POST "$BASE/search-text" "${hdr[@]}" -d '{"query":"healthcheck","limit":2}')
canary="rosie-smoke-$(date -u +%Y%m%dT%H%M%SZ)"
add_payload=$(printf '{"content":"%s","metadata":{"agent":"rosie","source":"self_improvement/memu_smoke_check.sh","type":"smoke"}}' "$canary")
add_resp=$(curl -sS -m 20 -X POST "$BASE/add" "${hdr[@]}" -d "$add_payload")
printf 'search=%s\n' "$(echo "$search_resp" | tr -d '\n' | cut -c1-220)"
printf 'search_text=%s\n' "$(echo "$search_text_resp" | tr -d '\n' | cut -c1-220)"
printf 'add=%s\n' "$(echo "$add_resp" | tr -d '\n' | cut -c1-220)"