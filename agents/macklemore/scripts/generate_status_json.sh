#!/usr/bin/env bash
# Macklemore - Generate infra_status.json
# Usage: bash agents/macklemore/scripts/generate_status_json.sh
set -euo pipefail

WORKSPACE="/Users/mfethe/openclaw-shared/workspace"
REPORT="$WORKSPACE/agents/macklemore/pulse_report.md"
JSON_OUT="$WORKSPACE/agents/macklemore/infra_status.json"

if [ ! -f "$REPORT" ]; then
  echo "{\"error\": \"pulse_report.md not found\"}" > "$JSON_OUT"
  exit 1
fi

# Extract values from pulse_report.md
DISK_PCT=$(grep -oE 'Root disk at [0-9]+' "$REPORT" | grep -oE '[0-9]+' || echo "null")
FREE_PAGES=$(grep -oE 'Free pages: [0-9]+' "$REPORT" | grep -oE '[0-9]+' || echo "null")
GATEWAY=$(grep -q "✅ OpenClaw process running" "$REPORT" && echo "true" || echo "false")
EDRIVE=$(grep -q "✅ EDrive mounted" "$REPORT" && echo "true" || echo "false")

cat <<EOF > "$JSON_OUT"
{
  "timestamp": "$(date -u +'%Y-%m-%dT%H:%M:%SZ')",
  "disk_percent": ${DISK_PCT:-null},
  "memory_free_pages": ${FREE_PAGES:-null},
  "gateway_running": $GATEWAY,
  "edrive_mounted": $EDRIVE
}
EOF

echo "✅ Generated infra_status.json"
