#!/bin/bash
set -euo pipefail

API_BASE="${ISSUEFLOW_API_BASE:-https://api-production-86f5.up.railway.app}"
SITE_URL="${ISSUEFLOW_SITE_URL:-https://issueflow.ai}"
WWW_URL="${ISSUEFLOW_WWW_URL:-https://www.issueflow.ai}"
APP_URL="${ISSUEFLOW_APP_URL:-https://app.issueflow.ai}"
MEMU_LOCAL="${MEMU_LOCAL_URL:-http://localhost:8000}"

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
  if curl -fsS --max-time 10 -X POST "$MEMU_LOCAL/search/recall" -H 'Content-Type: application/json' -d '{"query":"heartbeat test","limit":1}' >/tmp/memu-recall.$$ 2>/dev/null; then
    echo "memU recall        200 $MEMU_LOCAL/search/recall"
    cat /tmp/memu-recall.$$
    echo
  else
    echo "memU recall        FAIL $MEMU_LOCAL/search/recall"
  fi
else
  echo "memU local         FAIL $MEMU_LOCAL/health"
fi
rm -f /tmp/memu-local-health.$$ /tmp/memu-recall.$$
