#!/usr/bin/env bash
# Macklemore Memory Audit - Finds expired or low confidence memory tags
# Run: bash agents/macklemore/scripts/memory_audit.sh
set -euo pipefail

REPORT_FILE="agents/macklemore/memory_audit_report.md"
NOW=$(date '+%Y-%m-%d %H:%M')

echo "# Memory Audit — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

# Find expired tags
echo "## Expired Tags" >> "$REPORT_FILE"
# Assuming format [EXPIRES: YYYY-MM-DD]
TODAY=$(date '+%Y-%m-%d')
grep -roE '\[EXPIRES: [0-9]{4}-[0-9]{2}-[0-9]{2}\]' memory/ MEMORY.md 2>/dev/null | awk -v today="$TODAY" -F'[][]|: ' '{
  date_str=$3;
  if (date_str < today) {
    print "- " $0 " (Expired)"
  }
}' >> "$REPORT_FILE" || true

# Find low confidence tags
echo "" >> "$REPORT_FILE"
echo "## Low Confidence Entries" >> "$REPORT_FILE"
grep -rn '\[CONFIDENCE: low\]' memory/ MEMORY.md 2>/dev/null | awk -F':' '{print "- " $1 ":" $2}' >> "$REPORT_FILE" || true

echo "Audit complete. Report generated at $REPORT_FILE"
