#!/usr/bin/env bash
set -euo pipefail

# Fails if local code references forbidden items.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$ROOT_DIR"

fail=0

# 1) Local tools must not reference MEMU_DATABASE_URL
if rg -n "MEMU_DATABASE_URL" tools/ self_improvement/ agent-coordination/ \
  --glob '!self_improvement/scripts/setup_memu.py' \
  --glob '!self_improvement/memu/**' \
  --glob '!agent-coordination/BACKLOG.md' \
  --glob '!agent-coordination/agent-inboxes/**' \
  2>/dev/null; then
  echo "ERROR: Found MEMU_DATABASE_URL reference in local code. Local agents must use HTTPS memU endpoints." >&2
  fail=1
fi

# 2) No railway.internal references outside Railway runtime docs
# ignore references inside this script itself
if rg -n "\.railway\.internal" . \
  --glob '!docs/**' \
  --glob '!**/*.lock' \
  --glob '!secrets/**' \
  --glob '!self_improvement/memu/**' \
  --glob '!agent-coordination/**' \
  --glob '!scripts/memu_contract_check.sh' \
  2>/dev/null; then
  echo "ERROR: Found .railway.internal reference outside docs. This will break local agents." >&2
  fail=1
fi

exit $fail
