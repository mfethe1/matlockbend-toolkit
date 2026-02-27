#!/usr/bin/env bash
# Memory Learning Engine — Cross-Gateway Client
# Usage from any agent/gateway:
#   ./client.sh extract "session text here" agent_name
#   ./client.sh search "query"
#   ./client.sh health
#
# Environment:
#   LEARNING_ENGINE_URL — base URL (default: http://michaels-mac-mini.tailf243d5.ts.net:8765)
#   MEMU_API_KEY — memU API key (for direct mode fallback)

set -euo pipefail

ENGINE_URL="${LEARNING_ENGINE_URL:-http://michaels-mac-mini.tailf243d5.ts.net:8765}"

case "${1:-help}" in
  health)
    curl -s "$ENGINE_URL/health" | python3 -m json.tool 2>/dev/null || echo '{"ok":false}'
    ;;
  extract)
    TEXT="${2:?Usage: client.sh extract TEXT AGENT}"
    AGENT="${3:-unknown}"
    SESSION_ID="${4:-}"
    curl -s -X POST "$ENGINE_URL/extract" \
      -H "Content-Type: application/json" \
      -d "$(python3 -c "import json; print(json.dumps({'text': '''$TEXT''', 'agent': '$AGENT', 'session_id': '$SESSION_ID'}))")" \
      | python3 -m json.tool 2>/dev/null
    ;;
  search)
    QUERY="${2:?Usage: client.sh search QUERY}"
    LIMIT="${3:-5}"
    curl -s "$ENGINE_URL/search?q=$(python3 -c "import urllib.parse; print(urllib.parse.quote('$QUERY'))")&limit=$LIMIT" \
      | python3 -m json.tool 2>/dev/null
    ;;
  *)
    echo "Memory Learning Engine Client"
    echo "  health              — Check engine status"
    echo "  extract TEXT AGENT  — Extract learnings from text"
    echo "  search QUERY [N]   — Search existing memories"
    ;;
esac
