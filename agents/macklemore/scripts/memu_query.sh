#!/usr/bin/env bash
# memU Query CLI Wrapper
# Usage: ./memu_query.sh "search query" [k=3]
set -euo pipefail

QUERY="${1:-}"
LIMIT="${2:-3}"
MEMU_BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app/api/v1/memu}"

if [ -z "$QUERY" ]; then
  echo "Usage: $0 \"query string\" [limit]"
  exit 1
fi

# Load API Key logic (copied from health check)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

if [ -z "${MEMU_SHARED_SECRET:-}" ] && [ -z "${MEMU_API_KEY:-}" ]; then
  for f in "$WORKSPACE_ROOT/.env" "$WORKSPACE_ROOT/secrets/memu.env" "$HOME/.config/memu.env"; do
    if [ -f "$f" ]; then
      # shellcheck disable=SC1090
      set -a; . "$f"; set +a
      if [ -n "${MEMU_SHARED_SECRET:-}" ] || [ -n "${MEMU_API_KEY:-}" ]; then
        break
      fi
    fi
  done
fi

if [ -f "$WORKSPACE_ROOT/SECRETS.md" ]; then
  md_key=$(grep -Eo 'memu_[A-Za-z0-9_]+' "$WORKSPACE_ROOT/SECRETS.md" | head -n1 || true)
  if [ -n "$md_key" ]; then
    export MEMU_API_KEY="$md_key"
  fi
fi

KEY="${MEMU_API_KEY:-${MEMU_SHARED_SECRET:-}}"

if [ -z "$KEY" ]; then
  echo "Error: MEMU_API_KEY not found in environment or SECRETS.md"
  exit 1
fi

# Perform Search
curl -s -X POST "$MEMU_BASE_URL/search" \
  -H "Content-Type: application/json" \
  -H "X-MemU-Key: $KEY" \
  -d "{\"query\": \"$QUERY\", \"k\": $LIMIT}" | jq .
