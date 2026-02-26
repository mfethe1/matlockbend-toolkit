#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
SECRETS_FILE="${SECRETS_FILE:-/Users/mfethe/openclaw-shared/workspace/SECRETS.md}"
CURL_OPTS=(--connect-timeout 8 --max-time 20 --retry 2 --retry-delay 1 --retry-connrefused)

if [[ -z "${MEMU_API_KEY:-}" && -f "$SECRETS_FILE" ]]; then
  MEMU_API_KEY="$(awk -F'`' '/memU API Key/{print $2; exit}' "$SECRETS_FILE")"
fi

if [[ -z "${MEMU_API_KEY:-}" ]]; then
  echo "MEMU_PROBE_FAIL missing API key"
  exit 2
fi

probe() {
  local ep="$1" payload="$2"
  local body status
  body="$(mktemp -t memu_probe.XXXXXX)"
  status=$(curl "${CURL_OPTS[@]}" -sS -o "$body" -w "%{http_code}" \
    -X POST "$BASE_URL/api/v1/memu/$ep" \
    -H "X-MemU-Key: $MEMU_API_KEY" \
    -H "content-type: application/json" \
    -d "$payload" || true)

  if [[ "$status" != "200" ]]; then
    echo "MEMU_PROBE_FAIL endpoint=$ep status=$status body=$(cat "$body")"
    rm -f "$body"
    return 1
  fi

  echo "MEMU_PROBE_OK endpoint=$ep status=200"
  rm -f "$body"
}

probe "search" '{"query":"healthcheck","limit":1}'
probe "search-text" '{"query":"healthcheck","limit":1}'
probe "add" '{"content":"memu-probe-check","source":"memu_endpoint_probe.sh","memory_type":"episodic"}'

echo "MEMU_PROBE_ALL_OK"