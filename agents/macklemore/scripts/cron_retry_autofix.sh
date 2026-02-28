#!/bin/bash
# Macklemore - Cron Retry Autofix
# Implements robust cron retry logic via Python script
# Usage: bash agents/macklemore/scripts/cron_retry_autofix.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPORT_FILE="$SCRIPT_DIR/../cron_retry_report.md"

echo "# Cron Retry Report — $(date '+%Y-%m-%d %H:%M')" > "$REPORT_FILE"

# Run the python logic
python3 "$SCRIPT_DIR/cron_retry_debug.py" "$REPORT_FILE"

# Display report
cat "$REPORT_FILE"
