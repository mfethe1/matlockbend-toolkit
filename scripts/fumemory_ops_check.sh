#!/usr/bin/env bash
set -euo pipefail
ROOT="/Users/mfethe/openclaw-shared/workspace"
LOG_DIR="$ROOT/memu-dashboard/reports/ops-check"
mkdir -p "$LOG_DIR"
TS="$(date -u +%Y-%m-%dT%H-%M-%SZ)"
LOG="$LOG_DIR/${TS}.log"

# Load keys from SECRETS.md (no hardcoding in scripts)
SECRETS="$ROOT/SECRETS.md"
if [ -f "$SECRETS" ]; then
  export MEMU_API_KEY="$(awk -F'`' '/memU API Key/{print $2; exit}' "$SECRETS")"
  export BRAVE_API_KEY="$(awk -F'`' '/## Brave Search/{flag=1; next} flag && /API Key/{print $2; exit}' "$SECRETS")"
  export FIRECRAWL_API_KEY="$(awk -F'`' '/## Firecrawl/{flag=1; next} flag && /API Key/{print $2; exit}' "$SECRETS")"
fi

{
  echo "[fumemory-ops] ts=$TS"
  echo "[1] memu guardian check"
  python3 "$ROOT/tools/cron_guardian_check.py" || true

  echo "[2] memu QA gate (fixture-based smoke)"
  python3 "$ROOT/scripts/memu_qa_gate.py" \
    --data "$ROOT/tools/memu_qa/fixtures/memu_eval_healthy.json" \
    --thresholds "$ROOT/tools/memu_qa/config/thresholds.json" \
    --evidence-dir "$ROOT/tools/memu_qa/evidence/cron" || true

  echo "[3] md->memu sync dry-run"
  if [ -f "$ROOT/memu-dashboard/scripts/md_to_memu_sync.js" ]; then
    (cd "$ROOT/memu-dashboard" && node scripts/md_to_memu_sync.js --dry-run) || true
  fi

  echo "[4] auth contract diagnostics + artifact snapshot"
  AUTH_TMP="$LOG_DIR/auth-contract-check-${TS}.json"
  if python3 "$ROOT/tools/memu_auth_diagnostics.py" > "$AUTH_TMP" 2>> "$LOG"; then
    cp "$AUTH_TMP" "$ROOT/memu-dashboard/reports/auth-contract-check-${TS}.json"
    echo "auth_contract_report=$ROOT/memu-dashboard/reports/auth-contract-check-${TS}.json"
  else
    echo "auth contract diagnostics returned non-zero (captured for review): $AUTH_TMP"
    cp "$AUTH_TMP" "$ROOT/memu-dashboard/reports/auth-contract-check-${TS}.json" 2>/dev/null || true
  fi

  echo "[5] research pulse (brave + firecrawl if keys available)"
  python3 "$ROOT/tools/memu_research_pulse.py" || true

  echo "[6] skill acquisition scout (github + clawhub + arxiv)"
  python3 "$ROOT/tools/skill_scout.py" || true

  echo "[done]"
} >> "$LOG" 2>&1

echo "$LOG"
