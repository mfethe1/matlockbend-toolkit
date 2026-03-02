#!/bin/bash
# Cron health check script - written by Lenny
# Identifies cron jobs with errors and alerts if needed
OUTPUT=$(openclaw cron list | grep -i error)
if [ -n "$OUTPUT" ]; then
  echo "⚠️ CRON ERRORS DETECTED:"
  echo "$OUTPUT"
  exit 1
else
  echo "✅ All cron jobs are healthy."
  exit 0
fi
