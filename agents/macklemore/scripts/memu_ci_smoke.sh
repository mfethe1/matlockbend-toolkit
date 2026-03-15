#!/usr/bin/env bash
# memu_ci_smoke.sh — CI smoke tests for memU canonical endpoints
# Tests: /health (no auth), /search (auth required)
# Exit 0 = all pass, exit 1 = failures

set -uo pipefail

BASE="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app/api/v1/memu}"
KEY="${MEMU_API_KEY:-$(cat ~/.openclaw/secrets/memu_api_key 2>/dev/null || echo '')}"

PASS=0; FAIL=0

check() {
  local name="$1" expected="$2" actual="$3"
  if [[ "$actual" == "$expected" ]]; then
    echo "✅ $name (HTTP $actual)"
    PASS=$((PASS+1))
  else
    echo "❌ $name — expected $expected, got $actual"
    FAIL=$((FAIL+1))
  fi
}

# 1. Health — no auth needed
code=$(curl -sS -o /dev/null -w "%{http_code}" --max-time 10 "$BASE/health" 2>/dev/null || echo "000")
check "GET /health (no auth)" "200" "$code"

# 2. Search — no auth → 401
code=$(curl -sS -o /dev/null -w "%{http_code}" --max-time 10 -X POST "$BASE/search" \
  -H "Content-Type: application/json" -d '{"query":"test","limit":1}' 2>/dev/null || echo "000")
check "POST /search (no auth → 401)" "401" "$code"

# 3. Search — valid auth → 200
if [[ -n "$KEY" ]]; then
  code=$(curl -sS -o /dev/null -w "%{http_code}" --max-time 10 -X POST "$BASE/search" \
    -H "Content-Type: application/json" -H "X-API-Key: $KEY" -d '{"query":"test","limit":1}' 2>/dev/null || echo "000")
  check "POST /search (valid auth → 200)" "200" "$code"
else
  echo "⚠️  SKIP search-auth: no MEMU_API_KEY available"
fi

# 4. Write memory — valid auth → 200/201
if [[ -n "$KEY" ]]; then
  code=$(curl -sS -o /dev/null -w "%{http_code}" --max-time 10 -X POST "$BASE/add" \
    -H "Content-Type: application/json" -H "X-API-Key: $KEY" \
    -d '{"content":"ci smoke test ping","tags":["ci","smoke"],"source":"memu_ci_smoke"}' 2>/dev/null || echo "000")
  if [[ "$code" == "200" || "$code" == "201" ]]; then
    echo "✅ POST /add (write → $code)"
    PASS=$((PASS+1))
  else
    echo "❌ POST /memories — expected 200/201, got $code"
    FAIL=$((FAIL+1))
  fi
fi

echo ""
echo "Results: $PASS passed, $FAIL failed"
[[ $FAIL -eq 0 ]] && exit 0 || exit 1
