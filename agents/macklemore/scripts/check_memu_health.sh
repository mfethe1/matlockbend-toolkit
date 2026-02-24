#!/usr/bin/env bash
set -euo pipefail

# Lightweight local memU health check with retries + auth-header fallback
API_URL="${MEMU_API_URL:-}"
API_KEY="${MEMU_API_KEY:-${MEMU_SHARED_SECRET:-}}"
MAX_ATTEMPTS="${MEMU_HEALTH_ATTEMPTS:-3}"
CONNECT_TIMEOUT="${MEMU_HEALTH_CONNECT_TIMEOUT:-4}"
REQUEST_TIMEOUT="${MEMU_HEALTH_REQUEST_TIMEOUT:-10}"

if [[ -z "${API_URL}" ]]; then
  echo "memu_health: skipped (MEMU_API_URL not set)"
  exit 0
fi

build_headers() {
  local mode="$1"
  local -a headers
  headers=(-H "Content-Type: application/json")
  if [[ -n "${API_KEY}" ]]; then
    case "$mode" in
      bearer) headers+=(-H "Authorization: Bearer ${API_KEY}") ;;
      x-api-key) headers+=(-H "X-API-Key: ${API_KEY}") ;;
      x-memu-key) headers+=(-H "X-MemU-Key: ${API_KEY}") ;;
    esac
  fi
  printf '%s\n' "${headers[@]}"
}

health_once() {
  local mode="$1"
  local out_file="$2"
  local -a args=()
  while IFS= read -r header; do
    args+=("$header")
  done < <(build_headers "$mode")

  curl -sS -o "$out_file" -w "%{http_code} %{time_total}" \
    --connect-timeout "$CONNECT_TIMEOUT" --max-time "$REQUEST_TIMEOUT" \
    "${args[@]}" "${API_URL%/}/health"
}

attempt=1
while [[ "$attempt" -le "$MAX_ATTEMPTS" ]]; do
  for mode in bearer x-api-key x-memu-key; do
    tmp="$(mktemp)"
    result="$(health_once "$mode" "$tmp" || echo "000 -1")"
    code="${result%% *}"
    secs="${result##* }"
    ms="$(awk -v t="$secs" 'BEGIN{ if (t < 0) print -1; else printf "%d", t*1000 }')"

    if [[ "$code" == "200" ]]; then
      echo "memu_health: ok (mode=${mode}, latency_ms=${ms})"
      rm -f "$tmp"
      exit 0
    fi
    rm -f "$tmp"
  done

  if [[ "$attempt" -lt "$MAX_ATTEMPTS" ]]; then
    sleep "$attempt"
  fi
  attempt=$((attempt + 1))
done

echo "memu_health: degraded (health endpoint unreachable after ${MAX_ATTEMPTS} attempts)"
exit 1
