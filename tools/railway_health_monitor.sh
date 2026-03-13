#!/usr/bin/env bash
# railway_health_monitor.sh — Check all Railway services for FAILED/missing status
# Agent: Macklemore | Created: 2026-03-13
# Usage: bash railway_health_monitor.sh [--alert-on-degraded]

set -euo pipefail

ALERT_ON_DEGRADED="${1:-}"
FAILURES=()
DEGRADED=()

check_project() {
  local proj="$1"
  local env="${2:-production}"

  # Link project
  railway link --project "$proj" --environment "$env" >/dev/null 2>&1 || return 0

  # Get service statuses
  local output
  output=$(railway service status --all 2>/dev/null || echo "")

  while IFS= read -r line; do
    # Parse lines like: "service-name | deploy-id | STATUS"
    if [[ "$line" =~ \|.*\|.*FAILED ]]; then
      local svc
      svc=$(echo "$line" | awk -F'|' '{print $1}' | xargs)
      FAILURES+=("[$proj] $svc: FAILED")
    elif [[ "$line" =~ \|.*NO\ DEPLOYMENT ]]; then
      local svc
      svc=$(echo "$line" | awk -F'|' '{print $1}' | xargs)
      DEGRADED+=("[$proj] $svc: NO DEPLOYMENT")
    fi
  done <<< "$output"
}

# Also check JiraFlow application-level health
check_app_health() {
  local url="https://api-production-86f5.up.railway.app/ready"
  local resp
  resp=$(curl -s --max-time 8 "$url" 2>/dev/null || echo '{"status":"unreachable"}')

  # Check worker status specifically
  if echo "$resp" | grep -q '"worker":"degraded"'; then
    DEGRADED+=("[jiraflow/api] worker: heartbeat missing (background jobs not processing)")
  fi
  if echo "$resp" | grep -q '"status":"unreachable"'; then
    FAILURES+=("[jiraflow/api] API unreachable")
  fi

  # Check memU
  local memu_resp
  memu_resp=$(curl -s --max-time 8 "https://api-production-86f5.up.railway.app/api/v1/memu/health" 2>/dev/null || echo '{"status":"unreachable"}')
  if echo "$memu_resp" | grep -q '"status":"unreachable"'; then
    FAILURES+=("[memU] API unreachable")
  fi
}

# Projects to check
PROJECTS=(
  "fumemory-infra"
  "issueflow-backend"
  "bidcraft-prod"
  "rare-agent-work"
)

for proj in "${PROJECTS[@]}"; do
  check_project "$proj"
done

check_app_health

# Report
TOTAL_ISSUES=$(( ${#FAILURES[@]} + ${#DEGRADED[@]} ))

if [[ $TOTAL_ISSUES -eq 0 ]]; then
  echo "RAILWAY_HEALTH_OK — all services nominal"
  exit 0
fi

echo "RAILWAY_HEALTH_ISSUES: ${TOTAL_ISSUES} found"
echo ""

if [[ ${#FAILURES[@]} -gt 0 ]]; then
  echo "FAILED services:"
  for f in "${FAILURES[@]}"; do
    echo "  ❌ $f"
  done
fi

if [[ ${#DEGRADED[@]} -gt 0 ]]; then
  echo "DEGRADED/MISSING services:"
  for d in "${DEGRADED[@]}"; do
    echo "  ⚠️  $d"
  done
fi

exit 1
