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
  local tmp code body
  tmp=$(mktemp)
  code=$(curl -L --max-time 15 -sS -o "$tmp" -w '%{http_code}' "$url" 2>"$tmp.err" || true)
  body=$(head -c 160 "$tmp" | tr '\n' ' ')
  printf '%-18s %s %s\n' "$label" "$code" "$url"
  if [[ -n "$body" ]]; then
    echo "$body"
  elif [[ -s "$tmp.err" ]]; then
    tr '\n' ' ' < "$tmp.err"
    echo
  else
    echo "(no body)"
  fi
  rm -f "$tmp" "$tmp.err"
  [[ "$code" =~ ^[23] ]]
}

summarize_ready() {
  local ready_json="$1"
  python3 - <<'PY' "$ready_json"
import json, sys
try:
    data = json.loads(sys.argv[1])
except Exception:
    sys.exit(0)
checks = data.get('checks') or {}
problems = [f"{k}={v}" for k, v in checks.items() if v not in ('healthy', 'unknown')]
if problems:
    print('ready summary     ' + ', '.join(problems))
PY
}

echo "IssueFlow health sweep"
echo

check_http "site" "$SITE_URL"
check_http "www" "$WWW_URL" || true
check_http "app" "$APP_URL" || true
check_http "api /health" "$API_BASE/health"
ready_tmp=$(mktemp)
ready_code=$(curl -L --max-time 15 -sS -o "$ready_tmp" -w '%{http_code}' "$API_BASE/ready" || true)
printf '%-18s %s %s\n' "api /ready" "$ready_code" "$API_BASE/ready"
head -c 160 "$ready_tmp" | tr '\n' ' '
echo
if [[ "$ready_code" =~ ^[23] ]]; then
  summarize_ready "$(cat "$ready_tmp")"
fi
rm -f "$ready_tmp"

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
