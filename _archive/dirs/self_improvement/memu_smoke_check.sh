#!/usr/bin/env bash
set -euo pipefail

BASE="https://api-production-86f5.up.railway.app/api/v1/memu"
KEY="${MEMU_API_KEY:-${JIRAFLOW_API_KEY:-}}"
if [[ -z "$KEY" && -f "$HOME/.openclaw/secrets/memu_api_key" ]]; then
  KEY="$(cat "$HOME/.openclaw/secrets/memu_api_key")"
fi
if [[ -z "$KEY" ]]; then
  echo "ERROR: missing MEMU_API_KEY/JIRAFLOW_API_KEY and ~/.openclaw/secrets/memu_api_key" >&2
  exit 2
fi

call_json() {
  local endpoint="$1" payload="$2" headerName="$3"
  local body code
  body="$(mktemp)"
  code=$(curl -sS -m 20 -o "$body" -w '%{http_code}' -X POST "$BASE/$endpoint" \
    -H "$headerName: $KEY" -H 'Content-Type: application/json' -d "$payload")
  printf '%s|%s' "$code" "$(cat "$body")"
  rm -f "$body"
}

do_call() {
  local endpoint="$1" payload="$2"
  local out
  out="$(call_json "$endpoint" "$payload" "X-API-Key")"
  if [[ "${out%%|*}" == "401" ]]; then
    out="$(call_json "$endpoint" "$payload" "X-MemU-Key")"
  fi
  printf '%s' "$out"
}

search_payload='{"query":"healthcheck","top_k":2}'
search_text_payload='{"query":"healthcheck","limit":2}'
canary="rosie-smoke-$(date -u +%Y%m%dT%H%M%SZ)"
add_payload=$(printf '{"content":"%s","metadata":{"agent":"rosie","source":"self_improvement/memu_smoke_check.sh","type":"smoke"}}' "$canary")

search_out="$(do_call search "$search_payload")"
search_text_out="$(do_call search-text "$search_text_payload")"
add_out="$(do_call add "$add_payload")"

printf 'search_http=%s search=%s\n' "${search_out%%|*}" "$(echo "${search_out#*|}" | tr -d '\n' | cut -c1-220)"
printf 'search_text_http=%s search_text=%s\n' "${search_text_out%%|*}" "$(echo "${search_text_out#*|}" | tr -d '\n' | cut -c1-220)"
printf 'add_http=%s add=%s\n' "${add_out%%|*}" "$(echo "${add_out#*|}" | tr -d '\n' | cut -c1-220)"

[[ "${search_out%%|*}" == "200" && "${search_text_out%%|*}" == "200" && "${add_out%%|*}" == "200" ]] || exit 1
