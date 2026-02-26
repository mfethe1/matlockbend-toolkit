#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-smoke}"   # smoke | full | shard
SHARD="${2:-}"       # e.g. 1/4 when MODE=shard

case "$MODE" in
  smoke)
    npx playwright test \
      tests/e2e/01-landing.spec.ts \
      tests/e2e/02-login.spec.ts \
      tests/e2e/03-protected-routes.spec.ts \
      --reporter=line
    ;;
  full)
    npm run test:e2e
    ;;
  shard)
    if [[ -z "$SHARD" ]]; then
      echo "Usage: $0 shard <index/total>"
      exit 1
    fi
    npx playwright test --shard="$SHARD" --reporter=line
    ;;
  *)
    echo "Usage: $0 [smoke|full|shard <index/total>]"
    exit 1
    ;;
esac
