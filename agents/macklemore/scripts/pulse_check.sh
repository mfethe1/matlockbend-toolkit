#!/usr/bin/env bash
# Macklemore Pulse Check - Executable infra health scan
# Run: bash agents/macklemore/scripts/pulse_check.sh
set -euo pipefail

REPORT_FILE="agents/macklemore/pulse_report.md"
NOW=$(date '+%Y-%m-%d %H:%M')

echo "# Pulse Check — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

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
else
  FREE_MEM=$(free -m 2>/dev/null | awk '/Mem:/{print $4}' || echo "N/A")
  echo "Free memory: ${FREE_MEM}MB" >> "$REPORT_FILE"
fi

# 3. Git repo status (uncommitted work = risk)
echo "## Git" >> "$REPORT_FILE"
cd /Users/mfethe/openclaw-shared/workspace
DIRTY=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
if [ "$DIRTY" -gt 20 ]; then
  echo "⚠️  $DIRTY uncommitted changes — consider committing" >> "$REPORT_FILE"
else
  echo "✅ $DIRTY uncommitted changes" >> "$REPORT_FILE"
fi

# 4. EDrive mount check
echo "## EDrive" >> "$REPORT_FILE"
if [ -d "/Volumes/EDrive" ] || [ -d "$HOME/EDrive-mount" ]; then
  echo "✅ EDrive mounted" >> "$REPORT_FILE"
else
  echo "⚠️  EDrive NOT mounted" >> "$REPORT_FILE"
fi

# 5. OpenClaw gateway
echo "## Gateway" >> "$REPORT_FILE"
if pgrep -f "openclaw" &>/dev/null; then
  echo "✅ OpenClaw process running" >> "$REPORT_FILE"
else
  echo "⚠️  No OpenClaw process detected" >> "$REPORT_FILE"
fi

echo ""
echo "Pulse check complete. Report: $REPORT_FILE"
cat "$REPORT_FILE"
