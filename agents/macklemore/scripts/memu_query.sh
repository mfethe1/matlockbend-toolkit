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

MAX_MEMU_RETRIES=3

is_retryable_http() {
  case "$1" in
    429|500|502|503|504|000) return 0 ;;
    *) return 1 ;;
  esac
}

json_post() {
  local endpoint="$1"
  local payload="$2"
  local attempt=1
  local http_code body_file headers_file retry_after delay

  while [ "$attempt" -le "$MAX_MEMU_RETRIES" ]; do
    body_file="$(mktemp)"
    headers_file="$(mktemp)"

    http_code=$(curl -sS -X POST "$endpoint" \
      -H "Content-Type: application/json" \
      -H "X-MemU-Key: $KEY" \
      -d "$payload" \
      -D "$headers_file" -o "$body_file" -w "%{http_code}" 2>/dev/null || echo "000")

    if [ "$http_code" -ge 200 ] && [ "$http_code" -lt 300 ]; then
      cat "$body_file"
      rm -f "$body_file" "$headers_file"
      return 0
    fi

    echo "memU request failed (attempt $attempt/$MAX_MEMU_RETRIES): $endpoint => HTTP $http_code" >&2

    if is_retryable_http "$http_code" && [ "$attempt" -lt "$MAX_MEMU_RETRIES" ]; then
      retry_after=$(awk 'BEGIN{IGNORECASE=1} /^Retry-After:/ {gsub(/\r/, "", $2); print $2; exit}' "$headers_file")
      delay="$(retry_delay=$((2 ** attempt)); echo $retry_after | grep -E '^[0-9]+$' >/dev/null && echo "$retry_after" || echo "$retry_delay")"

      # Keep recovery short during local automation.
      [ "$delay" -gt 12 ] && delay=12
      rm -f "$body_file" "$headers_file"
      sleep "$delay"
      attempt=$((attempt + 1))
      continue
    fi

    rm -f "$body_file" "$headers_file"
    return 1
  done

  return 1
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
    result=$(json_post "$MEMU_BASE_URL/search" "{\"query\":\"$QUERY\",\"k\":$LIMIT}")
    echo "$result" | jq .
    ;;
  keyword)
    result=$(json_post "$MEMU_BASE_URL/search-text" "{\"query\":\"$QUERY\",\"k\":$LIMIT}")
    echo "$result" | jq .
    ;;
  *)
    echo "Unknown mode '$MODE'. Use fused, semantic, or keyword." >&2
    exit 2
    ;;
esac