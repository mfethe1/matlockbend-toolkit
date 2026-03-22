#!/usr/bin/env bash
#
# Upload E2E Smoke Test
# ---------------------
# Tests the full upload → extraction → estimate pipeline locally.
# Usage: ./scripts/test-upload-e2e.sh [base_url]
#
# Prerequisites:
#   - Server must be running (npm run dev or production)
#   - A valid Supabase auth session cookie (or test with --no-auth for 401 check)
#
# This script verifies:
#   1. Unauthenticated upload returns 401
#   2. Health endpoint is reachable
#   3. Upload with test PDF returns 200 + estimateId (requires auth cookie)
#

set -euo pipefail

BASE_URL="${1:-http://localhost:3000}"
FIXTURES_DIR="$(cd "$(dirname "$0")/../tests/fixtures" && pwd)"
TEST_PDF="${FIXTURES_DIR}/ecker-mock-construction.pdf"
PASS=0
FAIL=0
SKIP=0

green()  { printf "\033[32m%s\033[0m\n" "$1"; }
red()    { printf "\033[31m%s\033[0m\n" "$1"; }
yellow() { printf "\033[33m%s\033[0m\n" "$1"; }

check() {
  local name="$1"
  local expected_status="$2"
  local actual_status="$3"
  local body="$4"

  if [ "$actual_status" = "$expected_status" ]; then
    green "✅ $name (HTTP $actual_status)"
    PASS=$((PASS + 1))
  else
    red "❌ $name — expected HTTP $expected_status, got $actual_status"
    echo "   Body: $(echo "$body" | head -c 300)"
    FAIL=$((FAIL + 1))
  fi
}

echo "=========================================="
echo " BuildBid Upload E2E Smoke Test"
echo " Target: $BASE_URL"
echo "=========================================="
echo ""

# --- Test 1: Health check ---
echo "--- Test 1: Health endpoint ---"
HEALTH_BODY=$(curl -s -w "\n%{http_code}" "$BASE_URL/api/health" 2>/dev/null)
HEALTH_STATUS=$(echo "$HEALTH_BODY" | tail -1)
HEALTH_RESP=$(echo "$HEALTH_BODY" | head -1)
check "GET /api/health" "200" "$HEALTH_STATUS" "$HEALTH_RESP"

# --- Test 2: Unauthenticated upload → 401 ---
echo ""
echo "--- Test 2: Unauthenticated upload → 401 ---"
if [ ! -f "$TEST_PDF" ]; then
  yellow "⚠️  Test PDF not found at $TEST_PDF — skipping upload tests"
  SKIP=$((SKIP + 1))
else
  UNAUTH_BODY=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL/api/upload" \
    -F "files=@${TEST_PDF}" 2>/dev/null)
  UNAUTH_STATUS=$(echo "$UNAUTH_BODY" | tail -1)
  UNAUTH_RESP=$(echo "$UNAUTH_BODY" | head -1)
  check "POST /api/upload (no auth)" "401" "$UNAUTH_STATUS" "$UNAUTH_RESP"
fi

# --- Test 3: Upload with auth cookie (manual) ---
echo ""
echo "--- Test 3: Authenticated upload ---"
if [ -n "${SUPABASE_AUTH_COOKIE:-}" ]; then
  AUTH_BODY=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL/api/upload" \
    -H "Cookie: ${SUPABASE_AUTH_COOKIE}" \
    -F "files=@${TEST_PDF}" 2>/dev/null)
  AUTH_STATUS=$(echo "$AUTH_BODY" | tail -1)
  AUTH_RESP=$(echo "$AUTH_BODY" | head -1)

  if [ "$AUTH_STATUS" = "200" ]; then
    ESTIMATE_ID=$(echo "$AUTH_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin).get('estimateId',''))" 2>/dev/null || echo "")
    if [ -n "$ESTIMATE_ID" ]; then
      green "✅ Authenticated upload succeeded — estimateId: $ESTIMATE_ID"
      PASS=$((PASS + 1))
    else
      red "❌ Upload returned 200 but no estimateId in response"
      echo "   Body: $(echo "$AUTH_RESP" | head -c 300)"
      FAIL=$((FAIL + 1))
    fi
  else
    check "POST /api/upload (with auth)" "200" "$AUTH_STATUS" "$AUTH_RESP"
  fi
else
  yellow "⚠️  SUPABASE_AUTH_COOKIE not set — skipping authenticated upload test"
  yellow "   To test: export SUPABASE_AUTH_COOKIE='sb-access-token=...; sb-refresh-token=...'"
  SKIP=$((SKIP + 1))
fi

# --- Test 4: Batch upload endpoint (if exists) ---
echo ""
echo "--- Test 4: Batch upload (no auth) → 401 ---"
BATCH_BODY=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL/api/upload/batch" \
  -F "files=@${TEST_PDF}" 2>/dev/null)
BATCH_STATUS=$(echo "$BATCH_BODY" | tail -1)
BATCH_RESP=$(echo "$BATCH_BODY" | head -1)
check "POST /api/upload/batch (no auth)" "401" "$BATCH_STATUS" "$BATCH_RESP"

# --- Summary ---
echo ""
echo "=========================================="
echo " Results: ${PASS} passed, ${FAIL} failed, ${SKIP} skipped"
echo "=========================================="

if [ "$FAIL" -gt 0 ]; then
  exit 1
fi
