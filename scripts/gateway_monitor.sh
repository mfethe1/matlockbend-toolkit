#!/bin/bash
# Gateway Monitor Script
# Monitors gateway.err.log for rate limit errors and alerts.

LOG_FILE="/Users/mfethe/.openclaw/logs/gateway.err.log"
ALERT_FILE="/Users/mfethe/.openclaw/logs/gateway_alerts.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# Check last 50 lines for rate limit errors
if tail -n 50 "$LOG_FILE" | grep -q "API rate limit reached"; then
    echo "[$TIMESTAMP] ALERT: High rate of API errors detected in gateway.err.log" >> "$ALERT_FILE"
    # Potential action: restart gateway or pause agents (not implemented autonomously yet)
fi

# Check last 50 lines for timeout errors
if tail -n 50 "$LOG_FILE" | grep -q "LLM request timed out"; then
    echo "[$TIMESTAMP] ALERT: LLM timeouts detected in gateway.err.log" >> "$ALERT_FILE"
fi

exit 0
