#!/usr/bin/env bash
set -euo pipefail

# Lightweight local memU health check (non-fatal if env not configured)
API_URL="${MEMU_API_URL:-}"
API_KEY="${MEMU_API_KEY:-}"

if [[ -z "${API_URL}" ]]; then
  echo "memu_health: skipped (MEMU_API_URL not set)"
  exit 0
fi

HDR=(-H "Content-Type: application/json")
if [[ -n "${API_KEY}" ]]; then
  HDR+=( -H "Authorization: Bearer ${API_KEY}" )
fi

if curl -fsS "${HDR[@]}" "${API_URL%/}/health" >/dev/null 2>&1; then
  echo "memu_health: ok"
  exit 0
fi

echo "memu_health: degraded (health endpoint unreachable)"
exit 1
