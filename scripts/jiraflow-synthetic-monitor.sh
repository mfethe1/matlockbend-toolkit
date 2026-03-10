#!/bin/bash
# JiraFlow Hourly Synthetic Monitor
# Owner: Lenny (QA)
# Runs: hourly via OpenClaw cron
# Tests: health, environment, billing plans, auth flow

set -euo pipefail

API_URL="https://api-production-86f5.up.railway.app"
FRONTEND_URL="https://frontend-production-8e8c9.up.railway.app"
TELEGRAM_GROUP="-5176175603"

PASS=0
FAIL=0
ERRORS=""

check() {
  local name="$1"; local url="$2"; local field="$3"; local expected="$4"
  actual=$(curl -s --max-time 10 "$url" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d$field)" 2>/dev/null || echo "ERROR")
  if [ "$actual" = "$expected" ]; then
    PASS=$((PASS+1))
  else
    FAIL=$((FAIL+1))
    ERRORS="${ERRORS}\n  ✗ $name: got '$actual', expected '$expected'"
  fi
}

http_check() {
  local name="$1"; local url="$2"; local expected="${3:-200}"
  status=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 "$url" 2>/dev/null || echo "000")
  if [ "$status" = "$expected" ]; then
    PASS=$((PASS+1))
  else
    FAIL=$((FAIL+1))
    ERRORS="${ERRORS}\n  ✗ $name: HTTP $status (expected $expected)"
  fi
}

ttfb_check() {
  local name="$1"; local url="$2"; local threshold="${3:-2.0}"
  ttfb=$(curl -s -o /dev/null -w "%{time_starttransfer}" --max-time 15 "$url" 2>/dev/null || echo "99")
  ok=$(awk -v t="$ttfb" -v th="$threshold" 'BEGIN{print (t <= th ? "1" : "0")}')
  if [ "$ok" = "1" ]; then
    PASS=$((PASS+1))
  else
    FAIL=$((FAIL+1))
    ERRORS="${ERRORS}\n  ✗ $name: TTFB ${ttfb}s > ${threshold}s threshold"
  fi
}

# 1. Infrastructure
http_check "Frontend HTTP" "$FRONTEND_URL"
check "API health status"  "$API_URL/health" "['status']" "healthy"
check "API environment"    "$API_URL/health" "['environment']" "production"
ttfb_check "Frontend TTFB" "$FRONTEND_URL" "2.0"

# 2. Billing plans accessible
http_check "Billing plans endpoint" "$API_URL/api/v1/billing/plans"

PLANS_COUNT=$(curl -s --max-time 10 "$API_URL/api/v1/billing/plans" | python3 -c "import sys,json; print(len(json.load(sys.stdin)))" 2>/dev/null || echo "0")
if [ "$PLANS_COUNT" -ge "3" ] 2>/dev/null; then
  PASS=$((PASS+1))
else
  FAIL=$((FAIL+1))
  ERRORS="${ERRORS}\n  ✗ Billing plans count: got $PLANS_COUNT (expected >=3)"
fi

# 3. Auth endpoint reachable (400 = endpoint exists, args missing — acceptable)
AUTH_STATUS=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 -X POST "$API_URL/api/v1/auth/login" \
  -H "Content-Type: application/json" -d '{}' 2>/dev/null || echo "000")
if [ "$AUTH_STATUS" = "400" ] || [ "$AUTH_STATUS" = "422" ] || [ "$AUTH_STATUS" = "401" ]; then
  PASS=$((PASS+1))  # endpoint live, just rejected empty creds
else
  FAIL=$((FAIL+1))
  ERRORS="${ERRORS}\n  ✗ Auth endpoint: unexpected HTTP $AUTH_STATUS"
fi

TOTAL=$((PASS+FAIL))
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "[$TIMESTAMP] JiraFlow Synthetic: $PASS/$TOTAL passed"
if [ -n "$ERRORS" ]; then
  echo -e "Failures:$ERRORS"
fi

# Alert to Telegram on failure
if [ $FAIL -gt 0 ]; then
  MSG="🚨 JiraFlow Synthetics FAILED ($FAIL/$TOTAL checks)\n$(echo -e "$ERRORS")\n\nTime: $TIMESTAMP"
  openclaw message send --channel telegram --target "$TELEGRAM_GROUP" --message "$MSG" 2>/dev/null || true
fi

# Log result locally (plain + JSONL for analytics)
LOG_DIR="/Users/mfethe/openclaw-shared/workspace/logs"
LOG_FILE="$LOG_DIR/jiraflow-synthetic.log"
JSONL_FILE="$LOG_DIR/jiraflow-synthetic.jsonl"
mkdir -p "$LOG_DIR"
echo "$TIMESTAMP PASS=$PASS FAIL=$FAIL TOTAL=$TOTAL${ERRORS:+ ERRORS=$(echo -e "$ERRORS" | tr '\n' '|')}" >> "$LOG_FILE"
python3 - <<PY >> "$JSONL_FILE"
import json
print(json.dumps({
  "timestamp": "${TIMESTAMP}",
  "pass": ${PASS},
  "fail": ${FAIL},
  "total": ${TOTAL}
}))
PY

exit $([ $FAIL -eq 0 ] && echo 0 || echo 1)
