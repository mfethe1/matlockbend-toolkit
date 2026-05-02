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
load_memu_key() {
  if [ -n "${MEMU_API_KEY:-}" ]; then
    printf '%s' "$MEMU_API_KEY"
    return 0
  fi
  if [ -n "${MEMU_SHARED_SECRET:-}" ]; then
    printf '%s' "$MEMU_SHARED_SECRET"
    return 0
  fi
  local candidate
  for candidate in "$HOME/.openclaw/secrets/memu_api_key" "$HOME/.config/memu.env" "/Users/mfethe/openclaw-shared/workspace/secrets/memu.env"; do
    if [ -f "$candidate" ]; then
      if [[ "$candidate" == *.env ]]; then
        python3 - "$candidate" <<'PY'
import sys
from pathlib import Path
for line in Path(sys.argv[1]).read_text().splitlines():
    if line.startswith(("MEMU_API_KEY=", "MEMU_SHARED_SECRET=")):
        print(line.split("=", 1)[1].strip().strip('"').strip("'"))
        break
PY
        return 0
      fi
      tr -d '\n' < "$candidate"
      return 0
    fi
  done
  return 1
}

memu_probe() {
  local endpoint="$1"
  local body="$2"
  local key="$3"
  python3 - "$endpoint" "$body" "$key" <<'PY'
import json, sys, urllib.request, urllib.error
endpoint, body, key = sys.argv[1], sys.argv[2], sys.argv[3]
url = f"https://api-production-86f5.up.railway.app/api/v1/memu/{endpoint}"
payload = json.loads(body)
headers_to_try = ["X-MemU-Key", "X-API-Key"] if key else [None]
last = None
for header_name in headers_to_try:
    headers = {"Content-Type": "application/json"}
    if header_name:
        headers[header_name] = key
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            print(f"HTTP {r.status} via {header_name or 'no-auth'}")
            raise SystemExit(0)
    except urllib.error.HTTPError as e:
        last = (e.code, header_name or 'no-auth')
        if e.code in (401, 403) and header_name == "X-MemU-Key":
            continue
        print(f"HTTP {e.code} via {header_name or 'no-auth'}")
        raise SystemExit(0)
    except Exception as e:
        print(f"ERR {type(e).__name__}")
        raise SystemExit(0)
if last:
    print(f"HTTP {last[0]} via {last[1]}")
PY
}

API_KEY="$(load_memu_key || true)"
for endpoint in search search-text add; do
  if [ "$endpoint" = "add" ]; then
    BODY='{"content":"lenny health check test", "metadata":{"source":"lenny-qa","agent":"lenny","test":true}}'
  else
    BODY='{"query":"test","limit":1}'
  fi
  result=$(memu_probe "$endpoint" "$BODY" "$API_KEY")
  echo "Endpoint /api/v1/memu/$endpoint: $result"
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
