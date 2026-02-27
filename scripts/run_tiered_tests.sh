#!/usr/bin/env bash
set -euo pipefail

TIER="${1:-all}"
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TIMESTAMP="$(date -Iseconds)"

log(){ echo "[$TIMESTAMP] $*"; }

run_tier1(){
  log "Tier 1: nightly free checks (no LLM/network)"
  if [ -x "$ROOT_DIR/scripts/run_tests.sh" ]; then
    (cd "$ROOT_DIR" && ./scripts/run_tests.sh tests/test_lane_lock.py tests/test_event_consumer_metrics.py)
  elif command -v pytest >/dev/null 2>&1 && [ -f "$ROOT_DIR/tests/conftest.py" ]; then
    (cd "$ROOT_DIR" && pytest tests/test_lane_lock.py tests/test_event_consumer_metrics.py -q)
  else
    log "Tier 1 skipped: no test runner available (pytest missing and run_tests.sh absent)"
  fi
}

run_tier2(){
  log "Tier 2: weekly low-cost LLM-call tests (opt-in)"
  if [ -n "${ALLOW_LIVE_LLM:-}" ] && command -v pytest >/dev/null 2>&1; then
    (cd "$ROOT_DIR" && pytest tests/test_boot_entrypoint.py -q)
  else
    log "Tier 2 skipped: ALLOW_LIVE_LLM not set (default OFF)"
  fi
}

run_tier3(){
  log "Tier 3: moderate-cost messaging/e2e tests (opt-in)"
  if [ -n "${ALLOW_E2E:-}" ]; then
    log "Running project-level E2E tests (if present)"
    if [ -f "$ROOT_DIR/memu-oss/tests/test_pipeline.py" ]; then
      (cd "$ROOT_DIR/memu-oss" && pytest tests/test_pipeline.py -q)
    else
      log "No E2E test file present in memu-oss."
    fi
  else
    log "Tier 3 skipped: ALLOW_E2E not set (default OFF)"
  fi
}

case "$TIER" in
  tier1)
    run_tier1
    ;;
  tier2)
    run_tier2
    ;;
  tier3)
    run_tier3
    ;;
  all)
    run_tier1
    run_tier2
    run_tier3
    ;;
  *)
    echo "Unknown tier '$TIER'. Use tier1|tier2|tier3|all" >&2
    exit 2
    ;;
esac
