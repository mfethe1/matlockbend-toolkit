#!/bin/bash
# cron-retry.sh - Wrapper for cron jobs to handle API rate limits
# Usage: ./cron-retry.sh "command to run" [max_retries] [delay_seconds]

CMD="$1"
MAX_RETRIES="${2:-3}"
DELAY="${3:-60}"
LOG_FILE="$HOME/openclaw-shared/workspace/logs/cron-retry.log"
GATEWAY_LOG="$HOME/.openclaw/logs/gateway.err.log"

mkdir -p "$(dirname "$LOG_FILE")"

log() {
  echo "$(date '+%Y-%m-%dT%H:%M:%S') [$1] $2" >> "$LOG_FILE"
}

attempt=1
while [ $attempt -le $MAX_RETRIES ]; do
  log "INFO" "Attempt $attempt: $CMD"
  
  # Run command
  eval "$CMD"
  EXIT_CODE=$?
  
  if [ $EXIT_CODE -eq 0 ]; then
    log "SUCCESS" "Command succeeded."
    exit 0
  fi
  
  # Check for recent rate limit errors in gateway logs
  RECENT_ERRORS=$(tail -n 10 "$GATEWAY_LOG" 2>/dev/null | grep -i "rate limit")
  
  if [ -n "$RECENT_ERRORS" ]; then
    log "WARN" "Rate limit detected. Retrying in $DELAY seconds..."
    sleep "$DELAY"
    DELAY=$((DELAY * 2))
  else
    log "ERROR" "Command failed (exit $EXIT_CODE) without rate limit signature. Aborting."
    exit $EXIT_CODE
  fi
  
  ((attempt++))
done

log "FATAL" "Max retries reached."
exit 1
