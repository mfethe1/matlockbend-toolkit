#!/bin/bash
ERRORS=$(tail -n 100 /Users/mfethe/.openclaw/logs/gateway.err.log | grep -c "API rate limit reached")
if [ "$ERRORS" -gt 10 ]; then
  openclaw cron disable c8532140-1601-434d-a8c3-b1ab8faeaceb
  openclaw cron disable b76143f1-48d2-41c3-8d5c-dc4cef7af349
  echo "Disabled 2 heavy BB crons due to $ERRORS rate limit errors."
else
  echo "API health OK."
fi
