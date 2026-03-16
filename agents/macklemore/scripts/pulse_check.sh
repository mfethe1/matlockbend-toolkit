#!/usr/bin/env bash
# Macklemore Pulse Check - Executable infra health scan
# Run: bash agents/macklemore/scripts/pulse_check.sh
set -euo pipefail

REPORT_FILE="agents/macklemore/pulse_report.md"
NOW=$(date '+%Y-%m-%d %H:%M')

echo "# Pulse Check — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

print_top_memory_processes() {
  echo "### Top Memory Processes" >> "$REPORT_FILE"
  ps -axo pid,comm,%mem,rss | sort -k3 -nr | head -n 6 | awk 'NR==1{print "- "$0; next} {printf("- %s\n", $0)}' >> "$REPORT_FILE"
}

TOP_MEM_PRINTED=0

# 1. Disk usage (alert if >85%)
echo "## Disk" >> "$REPORT_FILE"
DISK_PCT=$(df -h / | awk 'NR==2{print $5}' | tr -d '%')
if [ "$DISK_PCT" -gt 85 ]; then
  echo "⚠️  Root disk at ${DISK_PCT}% — action needed" >> "$REPORT_FILE"
else
  echo "✅ Root disk at ${DISK_PCT}%" >> "$REPORT_FILE"
fi

# 2. Memory pressure
echo "## Memory" >> "$REPORT_FILE"
if command -v vm_stat &>/dev/null; then
  FREE_PAGES=$(vm_stat | awk '/Pages free/{gsub(/\./,"",$3); print $3}')
  echo "Free pages: $FREE_PAGES" >> "$REPORT_FILE"
  PREV_STATUS="agents/macklemore/infra_status.json"
  if [ -f "$PREV_STATUS" ]; then
    PREV_PAGES=$(grep -oE '"memory_free_pages": [0-9]+' "$PREV_STATUS" | grep -oE '[0-9]+' || echo "")
    if [ -n "$PREV_PAGES" ]; then
      DELTA=$((FREE_PAGES - PREV_PAGES))
      echo "Memory delta vs last run: $DELTA pages" >> "$REPORT_FILE"
      if [ "$DELTA" -lt -100000 ] && [ "$FREE_PAGES" -lt 20000 ]; then
        echo "⚠️  Severe memory drop (>100000 pages since last run, <328MB free)" >> "$REPORT_FILE"
        print_top_memory_processes
        TOP_MEM_PRINTED=1
      elif [ "$DELTA" -lt -100000 ]; then
        echo "ℹ️  Memory reclaimed by OS since last run (delta: ${DELTA} pages, free: ${FREE_PAGES} — OK)" >> "$REPORT_FILE"
      elif [ "$DELTA" -lt -5000 ] && [ "$FREE_PAGES" -lt 30000 ]; then
        echo "⚠️  Rapid memory decline (>5000 pages since last run, free<30000)" >> "$REPORT_FILE"
      fi
    fi
  fi
  if [ "$FREE_PAGES" -lt 10000 ]; then
    echo "⚠️  Low free pages (<10000) — memory pressure risk" >> "$REPORT_FILE"
    if [ "$TOP_MEM_PRINTED" -eq 0 ]; then
      print_top_memory_processes
      TOP_MEM_PRINTED=1
    fi
  fi
else
  FREE_MEM=$(free -m 2>/dev/null | awk '/Mem:/{print $4}' || echo "N/A")
  echo "Free memory: ${FREE_MEM}MB" >> "$REPORT_FILE"
  if [ "$FREE_MEM" != "N/A" ] && [ "$FREE_MEM" -lt 1024 ]; then
    echo "⚠️  Low free memory (<1024MB) — memory pressure risk" >> "$REPORT_FILE"
  fi
fi

# 3. Git repo status (uncommitted work = risk)
echo "## Git" >> "$REPORT_FILE"
cd /Users/mfethe/openclaw-shared/workspace
TOTAL_DIRTY=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
AGENT_DIRTY=$(git status --porcelain agents/ memory/ MEMORY.md TOOLS.md 2>/dev/null | wc -l | tr -d ' ')
echo "Total uncommitted: $TOTAL_DIRTY (agent-owned: $AGENT_DIRTY)" >> "$REPORT_FILE"
if [ "$AGENT_DIRTY" -gt 5 ]; then
  echo "⚠️  $AGENT_DIRTY agent-owned files uncommitted — auto-commit candidate" >> "$REPORT_FILE"
elif [ "$TOTAL_DIRTY" -gt 30 ]; then
  echo "ℹ️  $TOTAL_DIRTY total changes (mostly non-agent files, likely Mike's WIP)" >> "$REPORT_FILE"
else
  echo "✅ Git clean enough" >> "$REPORT_FILE"
fi

# 4. EDrive mount check
echo "## EDrive" >> "$REPORT_FILE"
if [ -d "/Volumes/EDrive" ] || [ -d "$HOME/EDrive-mount" ]; then
  echo "✅ EDrive mounted" >> "$REPORT_FILE"
else
  echo "⚠️  EDrive NOT mounted" >> "$REPORT_FILE"
fi

# 5. Railway / JiraFlow API health (direct endpoint check — CLI auth unreliable)
echo "## Railway" >> "$REPORT_FILE"
JIRAFLOW_URL="https://api-production-86f5.up.railway.app"
HTTP_CODE=$(curl -sf -o /dev/null -w "%{http_code}" --connect-timeout 8 "${JIRAFLOW_URL}/health" 2>/dev/null || echo "000")
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "401" ]; then
  echo "✅ JiraFlow API reachable (HTTP $HTTP_CODE)" >> "$REPORT_FILE"
else
  # Try root path as fallback
  HTTP_CODE2=$(curl -sf -o /dev/null -w "%{http_code}" --connect-timeout 8 "${JIRAFLOW_URL}/" 2>/dev/null || echo "000")
  if [ "$HTTP_CODE2" != "000" ]; then
    echo "✅ JiraFlow API reachable (HTTP $HTTP_CODE2)" >> "$REPORT_FILE"
  else
    echo "⚠️  JiraFlow API unreachable (HTTP $HTTP_CODE)" >> "$REPORT_FILE"
  fi
fi

# 6. OpenClaw gateway
echo "## Gateway" >> "$REPORT_FILE"
if pgrep -f "openclaw" &>/dev/null; then
  echo "✅ OpenClaw process running" >> "$REPORT_FILE"
else
  echo "⚠️  No OpenClaw process detected" >> "$REPORT_FILE"
fi

echo ""
echo "Pulse check complete. Report: $REPORT_FILE"
cat "$REPORT_FILE"
