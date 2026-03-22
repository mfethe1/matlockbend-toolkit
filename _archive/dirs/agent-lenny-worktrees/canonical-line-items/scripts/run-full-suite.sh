#!/usr/bin/env bash
# ============================================================
# BuildBid Full Test Suite Runner
# Runs all 4 test layers and produces a consolidated report.
# Usage: ./scripts/run-full-suite.sh [--ci]
# ============================================================

set -e
BASE_URL="${BASE_URL:-https://buildbid.app}"
CI_MODE="${1:-}"
REPORT_DIR="test-reports"
PASS=0
FAIL=0
SKIPPED=0

mkdir -p "$REPORT_DIR"

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║  BuildBid Full Test Suite                        ║"
echo "║  Target: $BASE_URL"
echo "╚══════════════════════════════════════════════════╝"
echo ""

run_layer() {
  local name="$1"
  local cmd="$2"
  echo "─────────────────────────────────────────────────────"
  echo "▶ Layer: $name"
  echo "─────────────────────────────────────────────────────"
  if eval "$cmd"; then
    echo "✅ $name PASSED"
    ((PASS++))
  else
    echo "❌ $name FAILED"
    ((FAIL++))
  fi
  echo ""
}

# ── Layer 1: Unit Tests (Vitest) ──────────────────────────────────────────────
run_layer "Unit Tests (vitest)" \
  "npx vitest run --reporter=verbose 2>&1 | tee $REPORT_DIR/unit-results.txt"

# ── Layer 2: TypeScript Compilation ─────────────────────────────────────────
run_layer "TypeScript Check (tsc --noEmit)" \
  "npx tsc --noEmit 2>&1 | tee $REPORT_DIR/tsc-results.txt && echo 'No TS errors'"

# ── Layer 3: API Contract Tests (Vitest against live) ───────────────────────
run_layer "API Contract Tests (integration)" \
  "BASE_URL=$BASE_URL npx vitest run tests/integration/api-contracts.test.ts --reporter=verbose 2>&1 | tee $REPORT_DIR/api-contract-results.txt"

# ── Layer 4: Security / RLS Matrix ───────────────────────────────────────────
run_layer "Security / RLS Matrix" \
  "BASE_URL=$BASE_URL npx vitest run tests/security/rls-tenant.test.ts --reporter=verbose 2>&1 | tee $REPORT_DIR/security-results.txt"

# ── Layer 5: Upload Integration Tests ────────────────────────────────────────
run_layer "Upload Integration Tests" \
  "BASE_URL=$BASE_URL npx vitest run tests/integration/upload-api.test.ts --reporter=verbose 2>&1 | tee $REPORT_DIR/upload-results.txt"

# ── Layer 6: Auth Callback Regression (Playwright) ──────────────────────────
run_layer "Auth Callback Regression (Playwright)" \
  "npx playwright test tests/auth/callback-regression.spec.ts --reporter=list 2>&1 | tee $REPORT_DIR/auth-regression-results.txt"

# ── Layer 7: E2E UI Automation (Playwright) ──────────────────────────────────
run_layer "E2E UI Automation (Playwright)" \
  "npx playwright test tests/e2e/ --reporter=list 2>&1 | tee $REPORT_DIR/e2e-results.txt"

# ── Summary ────────────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║  TEST SUITE COMPLETE                             ║"
echo "║  Layers Passed:  $PASS                                "
echo "║  Layers Failed:  $FAIL                                "
echo "╚══════════════════════════════════════════════════╝"
echo "Reports saved to: $REPORT_DIR/"
echo ""

if [ "$FAIL" -gt 0 ]; then
  exit 1
fi
