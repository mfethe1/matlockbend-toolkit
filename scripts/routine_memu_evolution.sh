#!/usr/bin/env bash
set -euo pipefail

VENV_PY="/home/michael-fethe/.openclaw/workspace/venv/bin/python3"
if [ ! -x "$VENV_PY" ]; then
  VENV_PY="python3"
fi

"$VENV_PY" /home/michael-fethe/.openclaw/workspace/memu-oss/scripts/memu_md_sync.py

KEY="${MEMU_API_KEY:-}"
if [ -z "$KEY" ] && [ -f "$HOME/.openclaw/secrets/memu_api_key" ]; then
  KEY="$(tr -d '\n' < "$HOME/.openclaw/secrets/memu_api_key")"
fi

if [ -z "$KEY" ]; then
  echo "Health: skipped (missing MEMU_API_KEY and ~/.openclaw/secrets/memu_api_key)"
else
  BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
  HEALTH=""
  if HEALTH=$(curl -sS -X GET "$BASE_URL/api/v1/memu/health" -H "X-API-Key: $KEY" 2>/dev/null); then
    echo "Health (X-API-Key): $HEALTH"
  elif HEALTH=$(curl -sS -X GET "$BASE_URL/api/v1/memu/health" -H "X-MemU-Key: $KEY" 2>/dev/null); then
    echo "Health (X-MemU-Key fallback): $HEALTH"
  else
    echo "Health: failed (both auth header styles)"
  fi
fi

echo "Triggering Memory System Evolution Research..."
