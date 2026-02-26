#!/bin/bash
# Mark a section of text with cache metadata

if [ -z "$1" ]; then
  echo "Usage: cache-mark.sh <content> [ttl-seconds]"
  echo "Example: cache-mark.sh \"Server status: OK\" 3600"
  exit 1
fi

CONTENT="$1"
TTL=${2:-3600}  # Default 1 hour

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

cat << EOF
<!-- cache:$TIMESTAMP ttl:$TTL -->
$CONTENT
<!-- /cache -->
EOF
