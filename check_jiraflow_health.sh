#!/bin/bash
set -euo pipefail

API_BASE="${ISSUEFLOW_API_BASE:-https://api-production-86f5.up.railway.app}"
SITE_URL="${ISSUEFLOW_SITE_URL:-https://issueflow.ai}"
WWW_URL="${ISSUEFLOW_WWW_URL:-https://www.issueflow.ai}"
APP_URL="${ISSUEFLOW_APP_URL:-https://app.issueflow.ai}"
MEMU_LOCAL="${MEMU_LOCAL_URL:-http://localhost:8000}"
MEMU_KEY_FILE="${MEMU_KEY_FILE:-$HOME/.openclaw/secrets/memu_api_key}"

load_memu_key() {
  if [[ -n "${MEMU_API_KEY:-}" ]]; then
    printf '%s' "$MEMU_API_KEY"
    return 0
  fi
  if [[ -n "${MEMU_SHARED_SECRET:-}" ]]; then
    printf '%s' "$MEMU_SHARED_SECRET"
    return 0
  fi
  if [[ -f "$MEMU_KEY_FILE" ]]; then
    tr -d '\r\n' < "$MEMU_KEY_FILE"
    return 0
  fi
  return 1
}

check_http() {
  local label="$1"
  local url="$2"
  local tmp code
  tmp=$(mktemp)
  code=$(curl -L --max-time 15 -sS -o "$tmp" -w '%{http_code}' "$url" || true)
  printf '%-18s %s %s\n' "$label" "$code" "$url"
  head -c 160 "$tmp" | tr '\n' ' '
  echo
  rm -f "$tmp"
  [[ "$code" =~ ^2|3 ]]
}

echo "IssueFlow health sweep"
echo

check_http "site" "$SITE_URL"
check_http "www" "$WWW_URL" || true
check_http "app" "$APP_URL" || true
check_http "api /health" "$API_BASE/health"
check_http "api /ready" "$API_BASE/ready"

if curl -fsS --max-time 10 "$MEMU_LOCAL/health" >/tmp/memu-local-health.$$ 2>/dev/null; then
  echo "memU local         200 $MEMU_LOCAL/health"
  cat /tmp/memu-local-health.$$
  echo
  if MEMU_KEY="$(load_memu_key 2>/dev/null)"; then
    recall_code=$(curl -sS --max-time 10 -o /tmp/memu-recall.$$ -w '%{http_code}' -X POST "$MEMU_LOCAL/search/recall" \
      -H 'Content-Type: application/json' \
      -H "X-API-Key: $MEMU_KEY" \
      -H "X-MemU-Key: $MEMU_KEY" \
      -d '{"query":"heartbeat test","limit":1}' || true)
    if [[ "$recall_code" =~ ^2 ]]; then
      echo "memU recall        $recall_code $MEMU_LOCAL/search/recall"
      cat /tmp/memu-recall.$$
      echo
    else
      echo "memU recall        $recall_code $MEMU_LOCAL/search/recall"
      head -c 200 /tmp/memu-recall.$$ | tr '\n' ' '
      echo
      search_code=$(curl -sS --max-time 10 -o /tmp/memu-search.$$ -w '%{http_code}' -X POST "$MEMU_LOCAL/search" \
        -H 'Content-Type: application/json' \
        -H "X-API-Key: $MEMU_KEY" \
        -d '{"query":"heartbeat test","limit":1}' || true)
      echo "memU search        $search_code $MEMU_LOCAL/search"
      head -c 200 /tmp/memu-search.$$ | tr '\n' ' '
      echo
    fi
  else
    echo "memU recall        SKIP missing MEMU_API_KEY"
  fi
else
  echo "memU local         FAIL $MEMU_LOCAL/health"
fi
rm -f /tmp/memu-local-health.$$ /tmp/memu-recall.$$ /tmp/memu-search.$$
