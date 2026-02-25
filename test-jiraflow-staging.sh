#!/bin/bash
# JiraFlow Staging - Comprehensive Test Suite
# Run this after billing fix is deployed

set -euo pipefail

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1" >&2
    exit 2
  }
}

require_cmd curl
require_cmd jq

DEFAULT_API_URL_STAGING="https://api-staging-5871.up.railway.app"
DEFAULT_FRONTEND_URL_STAGING="https://frontend-staging-13a7.up.railway.app"
DEFAULT_API_URL_PROD="https://api-production-86f5.up.railway.app"
DEFAULT_FRONTEND_URL_PROD="https://frontend-production-8e8c9.up.railway.app"

ENVIRONMENT="${ENVIRONMENT:-staging}"
SMOKE_ONLY="false"

for arg in "$@"; do
  case "$arg" in
    --prod|--production)
      ENVIRONMENT="production"
      ;;
    --staging)
      ENVIRONMENT="staging"
      ;;
    --smoke)
      SMOKE_ONLY="true"
      ;;
    "")
      ;;
    *)
      echo "Usage: $0 [--staging|--prod] [--smoke]" >&2
      exit 2
      ;;
  esac
done

if [ "$ENVIRONMENT" = "production" ]; then
  API_URL="${API_URL:-$DEFAULT_API_URL_PROD}"
  FRONTEND_URL="${FRONTEND_URL:-$DEFAULT_FRONTEND_URL_PROD}"
else
  API_URL="${API_URL:-$DEFAULT_API_URL_STAGING}"
  FRONTEND_URL="${FRONTEND_URL:-$DEFAULT_FRONTEND_URL_STAGING}"
fi

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

ENV_LABEL=$(printf "%s" "$ENVIRONMENT" | awk '{print toupper(substr($0,1,1)) tolower(substr($0,2))}')
echo "🧪 JiraFlow ${ENV_LABEL} Test Suite"
echo "==============================="
echo "API:      $API_URL"
echo "Frontend: $FRONTEND_URL"
echo "Mode:     $( [ "$SMOKE_ONLY" = "true" ] && echo "smoke" || echo "full" )"
echo ""

if [ "$ENVIRONMENT" = "production" ] && [ "$SMOKE_ONLY" != "true" ]; then
  echo -e "${YELLOW}⚠️  Running against PRODUCTION. This script will create a new test user.${NC}"
  echo ""
fi

# Test counter
PASS=0
FAIL=0

test_endpoint() {
    local name="$1"
    local url="$2"
    local expected_status="${3:-200}"
    
    echo -n "Testing $name... "
    status=$(curl -s -o /dev/null -w "%{http_code}" "$url")
    
    if [ "$status" = "$expected_status" ]; then
        echo -e "${GREEN}✓${NC} ($status)"
        PASS=$((PASS+1))
    else
        echo -e "${RED}✗${NC} (got $status, expected $expected_status)"
        FAIL=$((FAIL+1))
    fi
}

test_json_field() {
    local name="$1"
    local url="$2"
    local field="$3"
    local expected="$4"
    
    echo -n "Testing $name... "
    actual=$(curl -s "$url" | jq -r "$field")
    
    if [ "$actual" = "$expected" ]; then
        echo -e "${GREEN}✓${NC} ($actual)"
        PASS=$((PASS+1))
    else
        echo -e "${RED}✗${NC} (got '$actual', expected '$expected')"
        FAIL=$((FAIL+1))
    fi
}

echo "📡 1. Infrastructure Health Checks"
echo "-----------------------------------"
test_endpoint "Frontend" "$FRONTEND_URL" "200"
test_json_field "API Health" "$API_URL/health" ".status" "healthy"
EXPECTED_ENV=$( [ "$ENVIRONMENT" = "production" ] && echo "production" || echo "staging" )
test_json_field "API Environment" "$API_URL/health" ".environment" "$EXPECTED_ENV"

echo -n "Frontend TTFB... "
FRONTEND_TTFB=$(curl -s -o /dev/null -w "%{time_starttransfer}" "$FRONTEND_URL")
if awk -v t="$FRONTEND_TTFB" 'BEGIN{exit (t <= 1.0 ? 0 : 1)}'; then
    echo -e "${GREEN}✓${NC} (${FRONTEND_TTFB}s)"
    PASS=$((PASS+1))
else
    echo -e "${YELLOW}⚠${NC} slow (${FRONTEND_TTFB}s > 1.0s)"
fi

echo ""

if [ "$SMOKE_ONLY" = "true" ]; then
    echo "⚡ Smoke mode: stopping after infrastructure checks."
    echo -e "Passed: ${GREEN}$PASS${NC}"
    echo -e "Failed: ${RED}$FAIL${NC}"
    exit $([ $FAIL -eq 0 ] && echo 0 || echo 1)
fi

echo "💳 2. Billing Plans"
echo "-------------------"
test_endpoint "Billing Plans API" "$API_URL/api/v1/billing/plans" "200"

PLANS_COUNT=$(curl -s "$API_URL/api/v1/billing/plans" | jq 'length')
echo -n "Plan count... "
if [ "$PLANS_COUNT" = "5" ]; then
    echo -e "${GREEN}✓${NC} (5 plans)"
    PASS=$((PASS+1))
else
    echo -e "${RED}✗${NC} (got $PLANS_COUNT plans, expected 5)"
    FAIL=$((FAIL+1))
fi

echo -n "Starter plan pricing... "
STARTER_PRICE=$(curl -s "$API_URL/api/v1/billing/plans" | jq -r '.[] | select(.id=="starter") | .price_monthly')
if [ "$STARTER_PRICE" = "9900" ]; then
    echo -e "${GREEN}✓${NC} (\$99)"
    PASS=$((PASS+1))
else
    echo -e "${RED}✗${NC} (got \$$((STARTER_PRICE/100)), expected \$99)"
    FAIL=$((FAIL+1))
fi
echo ""

echo "👤 3. User Registration & Authentication"
echo "-----------------------------------------"

# Generate unique email
TIMESTAMP=$(date +%s)
TEST_EMAIL="test.${TIMESTAMP}@protelynx.ai"
TEST_ORG="Test Org ${TIMESTAMP}"

echo "Registering user: $TEST_EMAIL"
REGISTER_RESPONSE=$(curl -s -X POST "$API_URL/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d "{
    \"email\": \"$TEST_EMAIL\",
    \"password\": \"SecureTest2026!\",
    \"full_name\": \"Test User\",
    \"organization_name\": \"$TEST_ORG\"
  }")

TOKEN=$(echo "$REGISTER_RESPONSE" | jq -r '.tokens.access_token // empty')
USER_ID=$(echo "$REGISTER_RESPONSE" | jq -r '.user.id // empty')
ORG_ID=$(echo "$REGISTER_RESPONSE" | jq -r '.organization.id // empty')

if [ -n "$TOKEN" ] && [ "$TOKEN" != "null" ]; then
    echo -e "${GREEN}✓${NC} Registration successful"
    echo "  User ID: $USER_ID"
    echo "  Org ID: $ORG_ID"
    echo "  Token: ${TOKEN:0:30}..."
    PASS=$((PASS+1))
else
    echo -e "${RED}✗${NC} Registration failed"
    echo "$REGISTER_RESPONSE" | jq .
    FAIL=$((FAIL+1))
    echo ""
    echo "Cannot continue without valid token. Exiting."
    exit 1
fi
echo ""

echo "💰 4. Stripe Checkout (CRITICAL TEST)"
echo "--------------------------------------"
echo "Creating Stripe checkout session for Starter plan..."

CHECKOUT_RESPONSE=$(curl -s -X POST "$API_URL/api/v1/billing/checkout" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"plan_type\": \"starter\",
    \"billing_cycle\": \"monthly\",
    \"success_url\": \"$FRONTEND_URL/billing/success\",
    \"cancel_url\": \"$FRONTEND_URL/billing/cancel\"
  }")

CHECKOUT_URL=$(echo "$CHECKOUT_RESPONSE" | jq -r '.url // empty')
CHECKOUT_ERROR=$(echo "$CHECKOUT_RESPONSE" | jq -r '.error.details.debug.error_message // empty')

if [ -n "$CHECKOUT_URL" ] && [ "$CHECKOUT_URL" != "null" ]; then
    echo -e "${GREEN}✓✓✓ BILLING FIX SUCCESSFUL!${NC}"
    echo "  Stripe checkout URL created:"
    echo "  $CHECKOUT_URL"
    echo ""
    echo "  🎉 System is fully operational!"
    PASS=$((PASS+1))
elif [ -n "$CHECKOUT_ERROR" ]; then
    echo -e "${RED}✗✗✗ BILLING STILL BROKEN${NC}"
    echo "  Error: $CHECKOUT_ERROR"
    echo ""
    if echo "$CHECKOUT_ERROR" | grep -q "No Stripe price configured"; then
        echo -e "${YELLOW}⚠️  apply_plan_overrides() fix not deployed yet${NC}"
    fi
    FAIL=$((FAIL+1))
else
    echo -e "${RED}✗${NC} Unexpected response"
    echo "$CHECKOUT_RESPONSE" | jq .
    FAIL=$((FAIL+1))
fi
echo ""

echo "🔐 5. Stripe Checkout - All Plans"
echo "----------------------------------"
for PLAN in "pro" "team"; do
    echo -n "Testing $PLAN checkout... "
    
    PLAN_RESPONSE=$(curl -s -X POST "$API_URL/api/v1/billing/checkout" \
      -H "Authorization: Bearer $TOKEN" \
      -H "Content-Type: application/json" \
      -d "{
        \"plan_type\": \"$PLAN\",
        \"billing_cycle\": \"monthly\",
        \"success_url\": \"$FRONTEND_URL/billing/success\",
        \"cancel_url\": \"$FRONTEND_URL/billing/cancel\"
      }")
    
    PLAN_URL=$(echo "$PLAN_RESPONSE" | jq -r '.url // empty')
    
    if [ -n "$PLAN_URL" ] && [ "$PLAN_URL" != "null" ]; then
        echo -e "${GREEN}✓${NC}"
        PASS=$((PASS+1))
    else
        echo -e "${RED}✗${NC}"
        PLAN_ERROR=$(echo "$PLAN_RESPONSE" | jq -r '.error.details.debug.error_message')
        echo "  Error: $PLAN_ERROR"
        FAIL=$((FAIL+1))
    fi
done
echo ""

echo "📊 6. Test Results"
echo "==================="
echo -e "Passed: ${GREEN}$PASS${NC}"
echo -e "Failed: ${RED}$FAIL${NC}"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}✓✓✓ ALL TESTS PASSED!${NC}"
    echo ""
    echo "🚀 JiraFlow Staging is FULLY OPERATIONAL"
    echo ""
    echo "Next steps:"
    echo "  1. Test end-to-end Stripe checkout in browser"
    echo "  2. Connect Jira workspace"
    echo "  3. Create test tickets"
    echo "  4. Verify AI triage"
    echo "  5. Set up OAuth (Google/Microsoft)"
    exit 0
else
    echo -e "${YELLOW}⚠️  Some tests failed${NC}"
    echo ""
    echo "Most common issues:"
    echo "  1. Billing fix not deployed → Check git commit/push"
    echo "  2. Environment variables not loaded → Redeploy API service"
    echo "  3. Railway deployment still in progress → Wait 2-3 minutes"
    exit 1
fi
