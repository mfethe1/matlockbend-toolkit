#!/usr/bin/env bash
set -euo pipefail

# Fails if local code references forbidden items.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

fail=0

# 1) Local agent-facing code must not reference MEMU_DATABASE_URL directly.
#    Allowed: memu smoke test scripts for local infra validation (not for agents), docs, and migration utilities.
if rg -n "MEMU_DATABASE_URL" tools/ self_improvement/ agent-coordination/ scripts/ \
  --glob '!memory/**' \
  --glob '!scripts/memu_contract_check.sh' \
  --glob '!tools/memu_smoke_test_db.py' \
  --glob '!tools/memu_smoke_test.py' \
  --glob '!tools/memu_smoke_test_http.py' \
  --glob '!tools/memu_wrapper.py' \
  --glob '!self_improvement/memu/**' \
  --glob '!self_improvement/scripts/setup_memu.py' \
  --glob '!agent-coordination/BACKLOG.md' \
  --glob '!agent-coordination/agent-inboxes/**' \
  2>/dev/null; then
  echo "ERROR: Found MEMU_DATABASE_URL reference in local agent code. Local agents must use HTTPS memU endpoints." >&2
  fail=1
fi

# 2) No *.railway.internal references in agent-operable code.
if rg -n "\\.railway\\.internal" tools/ self_improvement/ agent-coordination/ scripts/ \
  --glob '!memory/**' \
  --glob '!docs/**' \
  --glob '!scripts/memu_contract_check.sh' \
  --glob '!self_improvement/memu/**' \
  --glob '!agent-coordination/**' \
  --glob '!**/*.lock' \
  --glob '!secrets/**' \
  2>/dev/null; then
  echo "ERROR: Found .railway.internal reference outside docs/runtime for local agents." >&2
  fail=1
fi

# 3) Probe public memU endpoint contract (auth + expected status behavior).
MEMU_BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
MEMU_API_KEY="${MEMU_API_KEY:-hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8}"
for ep in search search-text add; do
  code=$(curl -sS -o /tmp/memu_contract_body -w "%{http_code}" \
    "$MEMU_BASE_URL/api/v1/memu/$ep" \
    -H "X-MemU-Key: $MEMU_API_KEY" \
    -H "content-type: application/json" \
    -d '{"query":"health","limit":1,"text":"healthcheck"}' || true)
  body=$(cat /tmp/memu_contract_body 2>/dev/null || true)
  if [[ "$code" == "200" ]]; then
    echo "OK: /api/v1/memu/$ep reachable"
  elif [[ "$code" == "401" ]]; then
    echo "ERROR: /api/v1/memu/$ep auth failed (invalid X-MemU-Key)" >&2
    fail=1
  else
    echo "ERROR: /api/v1/memu/$ep unexpected status=$code body=$body" >&2
    fail=1
  fi
done

exit $fail
