#!/bin/bash
# Wrapper script to run a command with exponential backoff for rate limits.
# Usage: ./safe_run.sh <max_retries> <command> [args...]

MAX_RETRIES=$1
shift
CMD="$@"

RETRY_count=0
while [ $RETRY_count -lt $MAX_RETRIES ]; do
  eval "$CMD"
  EXIT_CODE=$?
  
  if [ $EXIT_CODE -eq 0 ]; then
    exit 0
  fi
  
  # Check if failure was likely rate limit (simple check for now, can be improved)
  # But since exit code doesn't capture stderr easily here without piping, we just retry on ANY failure 
  # that isn't a syntax error (127/126) if we assume transient errors.
  # For specific "429" detection, we'd need to parse logs.
  
  echo "Command failed with code $EXIT_CODE. Retrying in $((2**RETRY_count))s..."
  sleep $((2**RETRY_count))
  ((RETRY_count++))
done

echo "Command failed after $MAX_RETRIES retries."
exit $EXIT_CODE
