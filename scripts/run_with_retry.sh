#!/bin/bash
# run_with_retry.sh - A general-purpose exponential backoff retry wrapper for handling transient failures and rate limits
# Usage: ./run_with_retry.sh <max_retries> <initial_backoff_seconds> <command...>

if [ "$#" -lt 3 ]; then
  echo "Usage: $0 <max_retries> <initial_backoff_seconds> <command...>"
  exit 1
fi

MAX_RETRIES=$1
BACKOFF=$2
shift 2

for ((i=1; i<=MAX_RETRIES; i++)); do
  echo "[retry-wrapper] Attempt $i/$MAX_RETRIES: $@"
  "$@" && exit 0
  
  EXIT_CODE=$?
  if [ $i -lt $MAX_RETRIES ]; then
    echo "[retry-wrapper] Command failed with exit code $EXIT_CODE. Retrying in $BACKOFF seconds..."
    sleep $BACKOFF
    BACKOFF=$((BACKOFF * 2))
  fi
done

echo "[retry-wrapper] All $MAX_RETRIES attempts failed."
exit $EXIT_CODE