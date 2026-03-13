#!/usr/bin/env bash
# JiraFlow Command Dashboard — Macklemore
# Shows: pipeline counts, cron health, system status
# Usage: bash jiraflow_status.sh

set -euo pipefail

WORKSPACE="/Users/mfethe/openclaw-shared/workspace"
INFRA_JSON="$WORKSPACE/agents/macklemore/infra_status.json"
API_BASE="https://api-production-86f5.up.railway.app"
API_KEY_FILE="/Users/mfethe/.openclaw/secrets/jiraflow_api_key"

# Colors
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'; BOLD='\033[1m'

# Load API key
JIRAFLOW_API_KEY=""
if [ -f "$API_KEY_FILE" ]; then
  JIRAFLOW_API_KEY=$(cat "$API_KEY_FILE" | tr -d '[:space:]')
fi
if [ -z "$JIRAFLOW_API_KEY" ] && [ -n "${JIRAFLOW_API_KEY:-}" ]; then
  JIRAFLOW_API_KEY="${JIRAFLOW_API_KEY:-}"
fi

echo ""
echo -e "${BOLD}╔══════════════════════════════════════════════════════╗${NC}"
echo -e "${BOLD}║         🎤 MACKLEMORE — JiraFlow Dashboard            ║${NC}"
echo -e "${BOLD}╚══════════════════════════════════════════════════════╝${NC}"
echo -e "  Updated: $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo ""

# --- SYSTEM HEALTH ---
echo -e "${BOLD}── System Health ─────────────────────────────────────${NC}"
if [ -f "$INFRA_JSON" ]; then
  python3 - "$INFRA_JSON" << 'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
GREEN = '\033[0;32m'; RED = '\033[0;31m'; YELLOW = '\033[1;33m'; NC = '\033[0m'
def flag(ok): return f"{GREEN}✅{NC}" if ok else f"{RED}❌{NC}"
print(f"  Gateway:   {flag(d.get('gateway_running'))}  |  memU: {flag(d.get('memu_health_ok'))}  |  EDrive: {flag(d.get('edrive_mounted'))}")
print(f"  Disk:      {d.get('disk_percent',0)}% used  |  memU latency: {d.get('memu_latency_ms',0)}ms  |  Memories: {d.get('memu_memory_count','?')}")
cron_ok = d.get('cron_jobs_with_issues', 0) == 0
cron_slow = d.get('cron_slow_jobs_over_60s', 0)
print(f"  Cron:      {flag(cron_ok)} {d.get('cron_jobs_total',0)} jobs  |  {YELLOW}{cron_slow} slow (>60s){NC}  |  avg {d.get('cron_avg_last_duration_ms',0)//1000}s")
PYEOF
else
  echo -e "  ${RED}infra_status.json not found — run run_all.sh first${NC}"
fi
echo ""

# --- OAUTH STATUS ---
echo -e "${BOLD}── OAuth Tokens ──────────────────────────────────────${NC}"
OAUTH_JSON="$WORKSPACE/agents/macklemore/oauth_alerts.json"
if [ -f "$OAUTH_JSON" ]; then
  python3 - "$OAUTH_JSON" << 'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
GREEN = '\033[0;32m'; RED = '\033[0;31m'; YELLOW = '\033[1;33m'; NC = '\033[0m'
alerts = d.get('alerts', [])
if not alerts:
    print(f"  {GREEN}✅ All tokens healthy{NC}")
else:
    for a in alerts:
        icon = f"{RED}❌{NC}" if 'EXPIRED' in str(a.get('detail','')) else f"{YELLOW}⚠️{NC}"
        print(f"  {icon} {a['provider']}: {a['action']} ({a.get('detail','')})")
PYEOF
else
  echo -e "  ${YELLOW}⚠️  No OAuth data — run check_oauth_health.sh${NC}"
fi
echo ""

# --- JIRAFLOW API ---
echo -e "${BOLD}── JiraFlow API ──────────────────────────────────────${NC}"
if [ -n "$JIRAFLOW_API_KEY" ]; then
  HTTP_CODE=$(curl -s -o /tmp/jf_health.json -w "%{http_code}" \
    -H "X-API-Key: $JIRAFLOW_API_KEY" \
    "$API_BASE/api/v1/health" 2>/dev/null || echo "000")
  if [ "$HTTP_CODE" = "200" ]; then
    echo -e "  ${GREEN}✅ API reachable${NC} — $(cat /tmp/jf_health.json 2>/dev/null | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('status','ok'))" 2>/dev/null || echo 'ok')"
    # Try to get pipeline/contact counts
    STATS_CODE=$(curl -s -o /tmp/jf_stats.json -w "%{http_code}" \
      -H "X-API-Key: $JIRAFLOW_API_KEY" \
      "$API_BASE/api/v1/contacts/stats" 2>/dev/null || echo "000")
    if [ "$STATS_CODE" = "200" ]; then
      python3 - /tmp/jf_stats.json << 'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
print(f"  Contacts: {d.get('total',d.get('count','?'))}  |  Pipeline: {d.get('pipeline_count','?')}  |  Demos: {d.get('demos_booked','?')}")
PYEOF
    else
      echo -e "  Stats endpoint: HTTP $STATS_CODE (endpoint may differ)"
    fi
  else
    echo -e "  ${RED}❌ API unreachable — HTTP $HTTP_CODE${NC}"
  fi
else
  echo -e "  ${YELLOW}⚠️  No API key — set JIRAFLOW_API_KEY or create $API_KEY_FILE${NC}"
  # Still show reachability
  HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$API_BASE/api/v1/health" 2>/dev/null || echo "000")
  echo -e "  API reachability (no auth): HTTP $HTTP_CODE"
fi
echo ""

# --- BACKLOG SNAPSHOT ---
echo -e "${BOLD}── Backlog (Macklemore items) ────────────────────────${NC}"
BACKLOG="$WORKSPACE/agent-coordination/BACKLOG.md"
if [ -f "$BACKLOG" ]; then
  grep -A2 "assigned: Macklemore" "$BACKLOG" 2>/dev/null | grep -v "^--$" | \
    python3 -c "
import sys
lines = sys.stdin.read().strip().split('\n')
items = []
i = 0
while i < len(lines):
    line = lines[i].strip()
    if line.startswith('- **'):
        title = line.lstrip('- **').split('**')[0]
        status = ''
        if i+1 < len(lines) and 'STATUS:' in lines[i+1]:
            status = lines[i+1].split('STATUS:')[1].strip()
        items.append((title, status))
    i += 1
for t,s in items[:5]:
    icon = '✅' if s == 'done' else ('🔄' if s == 'in_progress' else '⏳')
    print(f'  {icon} {t}: {s}')
" 2>/dev/null || echo "  (parse error)"
else
  echo -e "  No BACKLOG.md found"
fi
echo ""
echo -e "${BOLD}══════════════════════════════════════════════════════${NC}"
