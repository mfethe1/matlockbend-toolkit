#!/usr/bin/env bash
# bootstrap-ccr.sh — install/verify the CCR graph-engineering setup on a host.
# Standard model registry: qtoken (qwen3.8-max, deepseek-v4-pro-0813) + zai (glm-5.3).
# Idempotent. Requires: node+npm, python3, sqlite3.
# Keys are read ONLY from local files — never passed as args, never printed.
set -euo pipefail

log() { echo "[bootstrap] $*"; }

# ---------- 1. CCR binary ----------
if ! command -v ccr >/dev/null 2>&1; then
  log "installing @musistudio/claude-code-router ..."
  npm install -g @musistudio/claude-code-router
fi
log "ccr: $(ccr --version 2>/dev/null || echo installed)"

# ---------- 2. key discovery (local files only) ----------
QTOKEN_KEY=""
if [ -f "$HOME/.hermes/.env" ]; then
  QTOKEN_KEY=$(grep -E '^(QTOKEN_PLAN_API_KEY|QTOKEN_API_KEY)=' "$HOME/.hermes/.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'"'" || true)
fi
[ -z "$QTOKEN_KEY" ] && QTOKEN_KEY="${QTOKEN_PLAN_API_KEY:-${QTOKEN_API_KEY:-}}"

GLM_KEY=""
if [ -f "$HOME/.hermes/.env" ]; then
  GLM_KEY=$(grep -E '^GLM_API_KEY=' "$HOME/.hermes/.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'"'" || true)
fi
[ -z "$GLM_KEY" ] && GLM_KEY="${GLM_API_KEY:-}"

log "qtoken key: ${QTOKEN_KEY:+present}${QTOKEN_KEY:-MISSING}"
log "zai/glm key: ${GLM_KEY:+present}${GLM_KEY:-MISSING}"

# ---------- 3. start CCR ----------
if ! lsof -nP -iTCP:3456 -sTCP:LISTEN >/dev/null 2>&1; then
  log "starting ccr ..."
  ccr start >/dev/null 2>&1 || true
  sleep 5
fi
curl -sf -m 5 http://127.0.0.1:3456/health >/dev/null || { echo "[bootstrap] FAIL: CCR not healthy on :3456"; exit 1; }
log "CCR healthy on :3456"

# ---------- 4. merge providers into registry (backup first) ----------
DB="$HOME/.claude-code-router/config.sqlite"
if [ ! -f "$DB" ]; then echo "[bootstrap] FAIL: no $DB (run 'ccr start' once interactively first)"; exit 1; fi
cp "$DB" "$DB.bak-$(date +%s)"

QTOKEN_KEY="$QTOKEN_KEY" GLM_KEY="$GLM_KEY" python3 - "$DB" <<'PYEOF'
import json, os, sqlite3, sys, time
db = sys.argv[1]
qt = os.environ.get("QTOKEN_KEY", "")
glm = os.environ.get("GLM_KEY", "")
con = sqlite3.connect(db)
row = con.execute("SELECT value_json FROM app_config WHERE key='default'").fetchone()
if not row:
    print("[bootstrap] FAIL: no 'default' config row; open CCR UI once to initialize"); sys.exit(1)
cfg = json.loads(row[0])
provs = {p["name"]: p for p in cfg.get("Providers", [])}
if qt:
    provs["qtoken"] = {
        "name": "qtoken",
        "api_base_url": "https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1/chat/completions",
        "api_key": qt,
        "models": ["qwen3.8-max", "deepseek-v4-pro-0813"],
        "transformer": {"use": ["openai"]},
    }
if glm:
    provs["zai"] = {
        "name": "zai",
        "api_base_url": "https://api.z.ai/api/coding/paas/v4/chat/completions",
        "api_key": glm,
        "models": ["glm-5.3"],
        "transformer": {"use": ["openai"]},
    }
cfg["Providers"] = list(provs.values())
con.execute("UPDATE app_config SET value_json=?, updated_at=? WHERE key='default'",
            (json.dumps(cfg), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
con.commit()
print("[bootstrap] registry providers:", ", ".join(provs.keys()))
PYEOF

# restart to pick up config
ccr stop >/dev/null 2>&1 || true; sleep 2
ccr start >/dev/null 2>&1; sleep 6
curl -sf -m 5 http://127.0.0.1:3456/health >/dev/null || { echo "[bootstrap] FAIL: CCR not healthy after restart"; exit 1; }

# ---------- 5. smoke probe (never writes; read-only /v1/messages) ----------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/probe.py" ]; then
  log "running smoke probe ..."
  OUT="/tmp/ccr-bootstrap-probe-$$"
  mkdir -p "$OUT"
  cd "$OUT"
  python3 "$SCRIPT_DIR/probe.py" 2>&1 | tail -5
  log "probe results: $OUT/results.json"
else
  log "probe.py not found next to bootstrap; skipping probe"
fi

# ---------- 6. wrapper path ----------
WRAPPER="$HOME/.claude-code-router/bin/ccr-claude-code-wrapper-default-claude-code"
if [ -f "$WRAPPER" ]; then
  log "claude wrapper ready: $WRAPPER"
else
  log "NOTE: wrapper not present yet — run 'ccr start' from a login shell once, or use 'ccr default-claude-code --' instead"
fi
log "DONE. Use loop-launch.sh for graph loops. Models: qtoken/qwen3.8-max, qtoken/deepseek-v4-pro-0813, zai/glm-5.3"
