#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

pkill -f "services/pulse-worker/index.js" || true
pkill -f "services/presence-api/src/index.js" || true

SHA="$(git rev-parse --short HEAD)"
export BUILD_SHA="$SHA"

nohup node services/pulse-worker/index.js > /tmp/openclaw-pulse.log 2>&1 &
nohup node services/presence-api/src/index.js > /tmp/openclaw-presence-api.log 2>&1 &

sleep 1
curl -fsS http://localhost:8787/build || true
echo
curl -fsS http://localhost:8787/systems || true
echo

echo "restart complete (build $SHA)"
