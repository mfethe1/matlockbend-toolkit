#!/bin/bash
# Gateway Monitor Script
# Monitors gateway.err.log for rate limit, timeout, and auth errors.
# Also checks if gateway is running and auto-recovers if needed.

LOG_FILE="/Users/mfethe/.openclaw/logs/gateway.err.log"
ALERT_FILE="/Users/mfethe/.openclaw/logs/gateway_alerts.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# Check if gateway is actually listening; restart via launchd kickstart if not
if ! nc -z -w 3 127.0.0.1 18789 2>/dev/null; then
    echo "[$TIMESTAMP] CRITICAL: Gateway port 18789 unreachable. Attempting kickstart." >> "$ALERT_FILE"
    launchctl kickstart -k gui/$(id -u)/ai.openclaw.gateway 2>/dev/null || true
fi

# Check last 50 lines for rate limit errors
if tail -n 50 "$LOG_FILE" | grep -q "API rate limit reached"; then
    echo "[$TIMESTAMP] ALERT: High rate of API errors detected in gateway.err.log" >> "$ALERT_FILE"
fi

# Check last 50 lines for timeout errors
if tail -n 50 "$LOG_FILE" | grep -q "LLM request timed out"; then
    echo "[$TIMESTAMP] ALERT: LLM timeouts detected in gateway.err.log" >> "$ALERT_FILE"
fi

# Check last 50 lines for OAuth token refresh failures
if tail -n 50 "$LOG_FILE" | grep -q "OAuth token refresh failed"; then
    echo "[$TIMESTAMP] CRITICAL: OAuth token refresh failed (likely openai-codex). Human re-auth required via 'openclaw auth'." >> "$ALERT_FILE"
fi

exit 0
