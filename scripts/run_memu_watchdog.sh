#!/usr/bin/env bash
set -euo pipefail

KEY="${MEMU_API_KEY:-}"
if [ -z "$KEY" ] && [ -f "$HOME/.openclaw/secrets/memu_api_key" ]; then
  KEY="$(tr -d '\n' < "$HOME/.openclaw/secrets/memu_api_key")"
fi

if [ -z "$KEY" ]; then
  echo "memU watchdog failed: missing MEMU_API_KEY and ~/.openclaw/secrets/memu_api_key"
  exit 2
fi

exec python3 "/home/michael-fethe/.openclaw/workspace/scripts/memu_watchdog.py" --api-key "$KEY"
