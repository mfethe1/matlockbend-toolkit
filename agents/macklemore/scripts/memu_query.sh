#!/usr/bin/env bash
# memU Query CLI Wrapper
# Usage: ./memu_query.sh "search query" [limit] [mode]
#   mode=fused (default): run semantic+keyword RRF retrieval via memu_fusion.py
#   mode=semantic|keyword: force single endpoint
set -euo pipefail

QUERY="${1:-}"
LIMIT="${2:-3}"
MODE="${3:-fused}"  # fused|semantic|keyword
MEMU_BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app/api/v1/memu}"

if [ -z "$QUERY" ]; then
  echo "Usage: $0 \"query string\" [limit] [fused|semantic|keyword]"
  exit 1
fi

# Load API Key logic (shared with health check)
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

# Normalize common typo in env URLs
MEMU_BASE_URL="${MEMU_BASE_URL//up-railway/up.railway}"

json_post() {
  local endpoint="$1"
  local payload="$2"
  curl -sS -X POST "$endpoint" \
    -H "Content-Type: application/json" \
    -H "X-MemU-Key: $KEY" \
    -d "$payload"
}

# Fused retrieval path (recommended): semantic + keyword + RRF, resilient fallback.
if [ "$MODE" = "fused" ]; then
  if result=$(python3 "$SCRIPT_DIR/memu_fusion.py" "$QUERY" "$LIMIT" 2>/dev/null); then
    echo "$result" | jq .
    exit 0
  else
    echo "fused retrieval unavailable; falling back to keyword-only search" >&2
    MODE="keyword"
  fi
fi

case "$MODE" in
  semantic)
    json_post "$MEMU_BASE_URL/search" "{\"query\":\"$QUERY\",\"k\":$LIMIT}" | jq .
    ;;
  keyword)
    json_post "$MEMU_BASE_URL/search-text" "{\"query\":\"$QUERY\",\"k\":$LIMIT}" | jq .
    ;;
  *)
    echo "Unknown mode '$MODE'. Use fused, semantic, or keyword." >&2
    exit 2
    ;;
esac