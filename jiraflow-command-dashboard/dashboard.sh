#!/usr/bin/env bash
# JiraFlow Command Dashboard — Macklemore
# Pulls live data from JiraFlow API and prints a terse status board
# Usage: ./dashboard.sh [--json]

set -euo pipefail

API_BASE="https://api-production-86f5.up.railway.app"
API_KEY_FILE="$HOME/.openclaw/secrets/jiraflow_api_key"
KEY="${JIRAFLOW_API_KEY:-$(cat "$API_KEY_FILE" 2>/dev/null || echo '')}"

RED='\033[0;31m'; GRN='\033[0;32m'; YLW='\033[1;33m'; BLU='\033[0;34m'; RST='\033[0m'; BOLD='\033[1m'

die() { echo -e "${RED}[ERR]${RST} $*" >&2; exit 1; }

api() {
  local path="$1"; shift
  curl -fsS --max-time 10 -H "X-API-Key: $KEY" "$API_BASE$path" "$@" 2>/dev/null
}

# ── Health ──────────────────────────────────────────────────────────────────
HEALTH=$(api /health 2>/dev/null || echo '{"status":"unreachable"}')
STATUS=$(echo "$HEALTH" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('status','?'))" 2>/dev/null || echo "?")
VERSION=$(echo "$HEALTH" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('version','?'))" 2>/dev/null || echo "?")
ENV=$(echo "$HEALTH" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('environment','?'))" 2>/dev/null || echo "?")

if [[ "$STATUS" == "healthy" ]]; then
  HEALTH_ICON="${GRN}●${RST}"
else
  HEALTH_ICON="${RED}●${RST}"
fi

# ── Billing Plans ────────────────────────────────────────────────────────────
PLANS=$(api /api/v1/billing/plans 2>/dev/null || echo '{}')
PLAN_COUNT=$(echo "$PLANS" | python3 -c "
import json,sys
d=json.load(sys.stdin)
items = d.get('data', d) if isinstance(d,dict) else d
print(len(items) if isinstance(items, list) else '?')
" 2>/dev/null || echo "?")

# ── Cron / Agents health (local) ─────────────────────────────────────────────
CRON_ERRORS=$(grep "$(date -u +%Y-%m-%dT)" /Users/mfethe/.openclaw/logs/gateway.err.log 2>/dev/null | grep -c "isError=true" || echo 0)
CRON_OVERLOADS=$(grep "$(date -u +%Y-%m-%dT)" /Users/mfethe/.openclaw/logs/gateway.err.log 2>/dev/null | grep -c "overloaded" || echo 0)

# ── memU health ──────────────────────────────────────────────────────────────
MEMU_HEALTH=$(curl -fsS --max-time 5 http://localhost:8711/api/v1/memu/health 2>/dev/null \
  || curl -fsS --max-time 8 https://api-production-86f5.up.railway.app/api/v1/memu/health 2>/dev/null \
  || echo '{"ok":false}')
MEMU_OK=$(echo "$MEMU_HEALTH" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('ok',False))" 2>/dev/null || echo "False")
MEMU_MEMORIES=$(echo "$MEMU_HEALTH" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('total_memories','?'))" 2>/dev/null || echo "?")

if [[ "$MEMU_OK" == "True" ]]; then
  MEMU_ICON="${GRN}●${RST}"
else
  MEMU_ICON="${RED}●${RST}"
fi

# ── Shared State ─────────────────────────────────────────────────────────────
SS_FILE="$HOME/.openclaw/workspace/shared_state/shared-state.json"
ACTIVE_AGENTS=$(python3 -c "
import json
with open('$SS_FILE') as f:
    d=json.load(f)
states = d.get('agent_states', {})
active = [k for k,v in states.items() if isinstance(v,dict) and v.get('status')=='active']
print(', '.join(active) if active else 'none')
" 2>/dev/null || echo "?")

# ── Print Dashboard ──────────────────────────────────────────────────────────
NOW=$(date '+%Y-%m-%d %H:%M %Z')
echo ""
echo -e "${BOLD}╔══════════════════════════════════════════════════╗${RST}"
echo -e "${BOLD}║       JiraFlow Command Dashboard — Macklemore    ║${RST}"
echo -e "${BOLD}╚══════════════════════════════════════════════════╝${RST}"
echo -e "  As of: ${BLU}${NOW}${RST}"
echo ""
echo -e "  ${BOLD}API${RST}          $HEALTH_ICON  ${STATUS} (v${VERSION}, ${ENV})"
echo -e "  ${BOLD}Billing Plans${RST}    ${YLW}${PLAN_COUNT}${RST} active plans"
echo -e "  ${BOLD}memU${RST}         $MEMU_ICON  ${MEMU_MEMORIES} memories"
echo -e "  ${BOLD}Active Agents${RST}   ${GRN}${ACTIVE_AGENTS}${RST}"
echo ""
echo -e "  ${BOLD}Today's embedded errors${RST}   ${RED}${CRON_ERRORS}${RST} total  (${CRON_OVERLOADS} overloads)"
echo ""

if [[ "${1:-}" == "--json" ]]; then
  python3 -c "
import json
print(json.dumps({
  'timestamp': '$(date -u +%Y-%m-%dT%H:%M:%SZ)',
  'api_status': '$STATUS',
  'api_version': '$VERSION',
  'env': '$ENV',
  'billing_plans': '$PLAN_COUNT',
  'memu_ok': '$MEMU_OK',
  'memu_memories': '$MEMU_MEMORIES',
  'active_agents': '$ACTIVE_AGENTS',
  'embedded_errors_today': $CRON_ERRORS,
  'overloads_today': $CRON_OVERLOADS
}, indent=2))
"
fi
