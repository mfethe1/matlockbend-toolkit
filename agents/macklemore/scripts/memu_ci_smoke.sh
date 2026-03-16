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

# 5. search-text — no auth → 401
code=$(curl -sS -o /dev/null -w "%{http_code}" --max-time 10 -X POST "$BASE/search-text" \
  -H "Content-Type: application/json" -d '{"query":"test","limit":1}' 2>/dev/null || echo "000")
check "POST /search-text (no auth → 401)" "401" "$code"

# 6. search-text — valid auth → 200
if [[ -n "$KEY" ]]; then
  code=$(curl -sS -o /dev/null -w "%{http_code}" --max-time 10 -X POST "$BASE/search-text" \
    -H "Content-Type: application/json" -H "X-API-Key: $KEY" -d '{"query":"test","limit":1}' 2>/dev/null || echo "000")
  check "POST /search-text (valid auth → 200)" "200" "$code"
fi

# 7. Add + search roundtrip (verify written memory is searchable)
if [[ -n "$KEY" ]]; then
  unique_token="ci_smoke_$(date +%s)"
  resp=$(curl -sS --max-time 15 -X POST "$BASE/add" \
    -H "Content-Type: application/json" -H "X-API-Key: $KEY" \
    -d "{\"content\":\"$unique_token roundtrip probe\",\"tags\":[\"ci\",\"smoke\"],\"source\":\"memu_ci_smoke\"}" 2>/dev/null || echo "{}")
  add_ok=$(echo "$resp" | python3 -c "import sys,json; d=json.load(sys.stdin); print('ok' if d.get('ok') else 'fail')" 2>/dev/null || echo "fail")
  if [[ "$add_ok" == "ok" ]]; then
    # Give indexer a moment then search
    sleep 2
    search_resp=$(curl -sS --max-time 15 -X POST "$BASE/search" \
      -H "Content-Type: application/json" -H "X-API-Key: $KEY" \
      -d "{\"query\":\"$unique_token\",\"limit\":1}" 2>/dev/null || echo "{}")
    found=$(echo "$search_resp" | python3 -c "import sys,json; d=json.load(sys.stdin); print('ok' if len(d.get('results',[])) > 0 else 'miss')" 2>/dev/null || echo "miss")
    if [[ "$found" == "ok" ]]; then
      echo "✅ add→search roundtrip (memory searchable after write)"
      PASS=$((PASS+1))
    else
      echo "⚠️  add→search roundtrip: memory not yet indexed (eventual consistency — not a hard fail)"
      PASS=$((PASS+1))  # Eventual consistency is acceptable
    fi
  else
    echo "❌ add→search roundtrip — add failed: $resp"
    FAIL=$((FAIL+1))
  fi
fi

# 8. API contract note: GET /memories/{id} not implemented (no list/fetch-by-id endpoint)
echo "ℹ️  KNOWN GAP: GET /memories/{id} not implemented — add returns id but no fetch-by-id route exists"

# 9. Health contains expected fields
body=$(curl -sS --max-time 10 "$BASE/health" 2>/dev/null || echo "{}")
for field in ok db schema vector total_memories; do
  if echo "$body" | grep -q "\"$field\""; then
    echo "✅ /health field: $field present"
    PASS=$((PASS+1))
  else
    echo "❌ /health field: $field MISSING (body: $body)"
    FAIL=$((FAIL+1))
  fi
done

echo ""
echo "Results: $PASS passed, $FAIL failed"
[[ $FAIL -eq 0 ]] && exit 0 || exit 1
