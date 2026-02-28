#!/usr/bin/env bash
# smart_run.sh - Wrapper for cron jobs to handle rate limits and retries
# Usage: ./smart_run.sh "Task Description" "primary_model" "fallback_model" "command..."

TASK="$1"
PRIMARY_MODEL="$2"
FALLBACK_MODEL="$3"
shift 3
CMD="$@"

MAX_RETRIES=2
RETRY_DELAY=60

log() {
  echo "$(date '+%Y-%m-%d %H:%M:%S') [smart_run] $1"
}

run_with_model() {
  local model="$1"
  log "Starting '$TASK' with model=$model..."
  
  # Inject model into environment or command arguments
  # Assuming the command uses OPENCLAW_MODEL env var or --model flag
  export OPENCLAW_MODEL="$model"
  
  # Execute the command
  eval "$CMD"
  local status=$?
  
  if [ $status -eq 0 ]; then
    log "Success: '$TASK' completed with model=$model."
    return 0
  elif [ $status -eq 124 ]; then
    log "Timeout: '$TASK' timed out with model=$model."
    return 124
  else
    # Check for rate limit in stderr/stdout if captured, or assume from exit code if specific
    # For now, treat non-zero as potential failure to retry
    log "Failure: '$TASK' failed with exit code $status."
    return $status
  fi
}

# Attempt 1: Primary Model
if run_with_model "$PRIMARY_MODEL"; then
  exit 0
fi

log "Rate limit or failure detected. Waiting ${RETRY_DELAY}s before fallback..."
sleep "$RETRY_DELAY"

# Attempt 2: Fallback Model
if run_with_model "$FALLBACK_MODEL"; then
  exit 0
fi

log "All attempts failed for '$TASK'."
exit 1
