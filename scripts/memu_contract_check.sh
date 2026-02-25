#!/usr/bin/env bash
set -euo pipefail

# Contract + smoke checks for memU agent-facing usage.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

fail=0

# 1) Local agent-facing code must not reference MEMU_DATABASE_URL directly.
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
  echo "ERROR: Found MEMU_DATABASE_URL reference in local agent code." >&2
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

# 3) Probe public memU endpoint contract with header fallback + endpoint-specific payloads.
MEMU_BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
MEMU_API_KEY="${MEMU_API_KEY:-${MEMU_SHARED_SECRET:-}}"
if [[ -z "$MEMU_API_KEY" && -f "$ROOT_DIR/SECRETS.md" ]]; then
  MEMU_API_KEY=$(python3 - "$ROOT_DIR/SECRETS.md" <<'PY'
import re, sys
text = open(sys.argv[1], encoding="utf-8", errors="ignore").read()
bt = chr(96)
pattern = rf"(?im)^\s*[-*]\s*\*\*memu[^\n:]*key[^\n:]*:\*\*\s*{bt}([^{bt}]+){bt}"
m = re.search(pattern, text)
print((m.group(1).strip() if m else ""))
PY
)
fi
[ -n "$MEMU_API_KEY" ] || { echo "ERROR: set MEMU_API_KEY or MEMU_SHARED_SECRET (or define memU key in SECRETS.md)" >&2; exit 2; }

probe_ep() {
  local ep="$1" payload="$2"
  local code body ok=0

  for hdr in "X-API-Key" "X-MemU-Key"; do
    code=$(curl -sS -o /tmp/memu_contract_body -w "%{http_code}" \
      "$MEMU_BASE_URL/api/v1/memu/$ep" \
      -H "$hdr: $MEMU_API_KEY" \
      -H "content-type: application/json" \
      -d "$payload" || true)
    body=$(cat /tmp/memu_contract_body 2>/dev/null || true)

    if [[ "$code" == "200" ]]; then
      echo "OK: /api/v1/memu/$ep reachable via $hdr"
      ok=1
      break
    fi
  done

  if [[ "$ok" -eq 0 ]]; then
    echo "ERROR: /api/v1/memu/$ep failed (last_status=$code body=$body)" >&2
    return 1
  fi
  return 0
}

probe_ep "search" '{"agent_id":"agent/main/winnie","query":"health","limit":1}' || fail=1
probe_ep "search-text" '{"agent_id":"agent/main/winnie","query":"health","limit":1}' || fail=1
probe_ep "add" '{"agent_id":"agent/main/winnie","content":"memu-contract-probe","memory_type":"episodic","metadata":{"source":"contract-check"}}' || fail=1

exit $fail
