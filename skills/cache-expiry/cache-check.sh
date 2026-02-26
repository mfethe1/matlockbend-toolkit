#!/bin/bash
# Check if a cache block is expired

FILE=$1
BLOCK_START_LINE=$2

if [ -z "$FILE" ] || [ -z "$BLOCK_START_LINE" ]; then
  echo "Usage: cache-check.sh <file> <line-number>"
  exit 2
fi

# Extract cache timestamp and TTL
CACHE_LINE=$(sed -n "${BLOCK_START_LINE}p" "$FILE")
TIMESTAMP=$(echo "$CACHE_LINE" | grep -o 'cache:[^[:space:]]*' | cut -d: -f2-)
TTL=$(echo "$CACHE_LINE" | grep -o 'ttl:[0-9]*' | cut -d: -f2)

if [ -z "$TIMESTAMP" ] || [ -z "$TTL" ]; then
  echo "ERROR: Not a cache block or missing metadata"
  exit 2
fi

# Convert to epoch (macOS compatible)
if date -j -f "%Y-%m-%dT%H:%M:%SZ" "$TIMESTAMP" +%s >/dev/null 2>&1; then
  # macOS
  CACHED_AT=$(date -j -f "%Y-%m-%dT%H:%M:%SZ" "$TIMESTAMP" +%s)
else
  # Linux
  CACHED_AT=$(date -d "$TIMESTAMP" +%s 2>/dev/null)
fi

NOW=$(date +%s)
EXPIRES_AT=$((CACHED_AT + TTL))

if [ $NOW -gt $EXPIRES_AT ]; then
  echo "EXPIRED (cached at $TIMESTAMP, TTL ${TTL}s, now $NOW)"
  exit 1
else
  REMAINING=$((EXPIRES_AT - NOW))
  echo "VALID (${REMAINING}s remaining)"
  exit 0
fi
