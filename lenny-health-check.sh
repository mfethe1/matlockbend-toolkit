#!/bin/bash
set -euo pipefail
# Lenny's Health Check Script

CURL_BIN="$(command -v curl || true)"
if [ -z "$CURL_BIN" ] && [ -x /usr/bin/curl ]; then
  CURL_BIN=/usr/bin/curl
fi

fetch_json() {
  local url="$1"
  if [ -n "$CURL_BIN" ]; then
    "$CURL_BIN" -fsS "$url"
  else
    python3 - "$url" <<'PY'
import sys, urllib.request
with urllib.request.urlopen(sys.argv[1], timeout=20) as r:
    print(r.read().decode())
PY
  fi
}

post_code() {
  local url="$1"
  local body="$2"
  local key="$3"
  python3 - "$url" "$body" "$key" <<'PY'
import json, sys, urllib.request, urllib.error
url, body, key = sys.argv[1], sys.argv[2], sys.argv[3]
headers = {"Content-Type": "application/json"}
if key:
    headers["X-API-Key"] = key
req = urllib.request.Request(url, data=body.encode(), headers=headers)
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        print(r.status)
except urllib.error.HTTPError as e:
    print(e.code)
except Exception:
    print("ERR")
PY
}

echo "Checking JiraFlow backend..."
status=$(fetch_json "https://api-production-86f5.up.railway.app/ready" | grep -o '"status":"ready"' || true)
if [ -z "$status" ]; then
  echo "JiraFlow is degraded!"
else
  echo "JiraFlow is healthy."
fi

echo "Checking memU endpoints..."
KEY_FILE="$HOME/.openclaw/secrets/memu_api_key"
if [ -f "$KEY_FILE" ]; then
  API_KEY=$(tr -d '\n' < "$KEY_FILE")
else
  API_KEY=""
fi

for endpoint in search search-text add; do
  if [ "$endpoint" = "add" ]; then
    BODY='{"content":"lenny health check test", "source":"lenny-qa", "agent":"lenny", "type":"note", "metadata":{"test":true}}'
  else
    BODY='{"query":"test","limit":1}'
  fi
  code=$(post_code "https://api-production-86f5.up.railway.app/api/v1/memu/$endpoint" "$BODY" "$API_KEY")
  echo "Endpoint /api/v1/memu/$endpoint: HTTP $code"
done

echo "Checking Cron Jobs for Errors..."
cron_errors=$(openclaw cron list --json 2>/dev/null | python3 - <<'PY'
import json, sys
raw = sys.stdin.read().strip()
if not raw:
    raise SystemExit(0)
data = json.loads(raw)
jobs = data.get('jobs', data if isinstance(data, list) else [])
for job in jobs:
    state = job.get('state') or {}
    errs = state.get('consecutiveErrors', 0)
    if errs > 0:
        print(f"{job.get('name')} ({job.get('id')}) - {errs} errors: {state.get('lastError','unknown')}")
PY
)

if [ -n "$cron_errors" ]; then
  echo "WARNING: The following cron jobs have consecutive errors:"
  echo "$cron_errors"
else
  echo "All cron jobs are healthy."
fi
