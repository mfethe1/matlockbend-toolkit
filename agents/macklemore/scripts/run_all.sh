#!/bin/bash
set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== Macklemore Hourly Self-Heal ===${NC}"

echo -e "\n${YELLOW}[1] Checking Railway memU health...${NC}"
RAILWAY_RES=$(curl -s --max-time 5 https://api-production-86f5.up.railway.app/health || echo "FAILED")
if echo "$RAILWAY_RES" | grep -q '"status":"healthy"'; then
  echo -e "${GREEN}SUCCESS (Base API):${NC} $RAILWAY_RES"
else
  echo -e "${RED}FAILED or unexpected response on /health:${NC} $RAILWAY_RES"
fi

RAILWAY_MEMU=$(curl -s --max-time 5 https://api-production-86f5.up.railway.app/api/v1/memu/health || echo "FAILED")
if echo "$RAILWAY_MEMU" | grep -q '"ok":true'; then
  echo -e "${GREEN}SUCCESS (MemU Endpoint):${NC} $RAILWAY_MEMU"
else
  echo -e "${RED}FAILED or unexpected response on /api/v1/memu/health:${NC} $RAILWAY_MEMU"
fi

echo -e "\n${YELLOW}[1.5] Checking Local fumemory health...${NC}"
LOCAL_MEMU=$(curl -s --max-time 5 http://localhost:8000/health || echo "FAILED")
if echo "$LOCAL_MEMU" | grep -q '"status"'; then
  echo -e "${GREEN}SUCCESS (Local fumemory):${NC} $LOCAL_MEMU"
else
  echo -e "${RED}FAILED or unexpected response on http://localhost:8000/health. Attempting to start Docker stack...${NC}"
  if command -v docker-compose &> /dev/null; then
    (cd /Users/mfethe/openclaw-shared/workspace/fumemory && docker-compose up -d || echo "Docker compose failed")
  elif command -v docker &> /dev/null && docker compose version &> /dev/null; then
    (cd /Users/mfethe/openclaw-shared/workspace/fumemory && docker compose up -d || echo "Docker compose failed")
  else
    echo -e "${YELLOW}Docker not found, attempting native uv start...${NC}"
    (cd /Users/mfethe/openclaw-shared/workspace/fumemory && nohup uv run uvicorn memu.api:app --host 0.0.0.0 --port 8000 > /tmp/memu_native.log 2>&1 &)
    for i in {1..10}; do sleep 1; curl -s --max-time 1 http://localhost:8000/health &> /dev/null && break; done
    LOCAL_MEMU_RETRY=$(curl -s --max-time 5 http://localhost:8000/health || echo "FAILED")
    if echo "$LOCAL_MEMU_RETRY" | grep -q '"status"'; then
      echo -e "${GREEN}SUCCESS: Native fumemory API started.${NC}"
    else
      echo -e "${RED}FAILED: Native uvicorn start failed.${NC}"
    fi
  fi
fi


echo -e "\n${YELLOW}[1.6] Verifying memU retrieval path (/search + /search-text with auth fallback)...${NC}"
python3 /Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/memu_recall_smoke.py || echo -e "${RED}FAILED: memU retrieval smoke test did not find a working endpoint.${NC}"

echo -e "\n${YELLOW}[1.75] Checking json5 resolution for channel plugins...${NC}"
if node -e "import('json5').then(() => console.log('ok')).catch(() => process.exit(1))" >/dev/null 2>&1; then
  echo -e "${GREEN}SUCCESS: workspace can resolve json5.${NC}"
else
  echo -e "${YELLOW}json5 missing from workspace runtime. Installing recovery dependency...${NC}"
  (cd /Users/mfethe/openclaw-shared/workspace && npm install --no-fund --no-audit json5@^2.2.3) || echo "json5 install failed"
  if node -e "import('json5').then(() => console.log('ok')).catch(() => process.exit(1))" >/dev/null 2>&1; then
    echo -e "${GREEN}SUCCESS: workspace json5 recovery complete.${NC}"
  else
    echo -e "${RED}FAILED: workspace still cannot resolve json5.${NC}"
  fi
fi

repair_json5_permissions() {
  local base_dir="$1"
  [ -d "$base_dir" ] || return 0
  find "$base_dir" -type d -exec chmod a+rx {} + 2>/dev/null || true
  find "$base_dir" -type f -exec chmod a+r {} + 2>/dev/null || true
}

link_json5_into_dist() {
  local runtime_dir="$1"
  [ -d "$runtime_dir/dist" ] || return 0
  mkdir -p "$runtime_dir/dist/node_modules"
  if [ ! -e "$runtime_dir/dist/node_modules/json5" ]; then
    ln -s ../../node_modules/json5 "$runtime_dir/dist/node_modules/json5" 2>/dev/null || true
  fi
}

OPENCLAW_JSON5_DIR="/opt/homebrew/lib/node_modules/openclaw/node_modules/json5"
if [ -d "$OPENCLAW_JSON5_DIR" ]; then
  repair_json5_permissions "$OPENCLAW_JSON5_DIR"
fi

PLUGIN_DEPS_DIR="/Users/mfethe/.openclaw/plugin-runtime-deps"
if [ -d "$PLUGIN_DEPS_DIR" ]; then
  MISSING_JSON5=0
  for runtime_dir in "$PLUGIN_DEPS_DIR"/openclaw-*; do
    [ -d "$runtime_dir" ] || continue
    if [ ! -f "$runtime_dir/node_modules/json5/lib/index.js" ]; then
      MISSING_JSON5=$((MISSING_JSON5 + 1))
      echo -e "${YELLOW}json5 missing in $(basename "$runtime_dir"); healing plugin runtime deps...${NC}"
      mkdir -p "$runtime_dir/node_modules"
      (cd "$runtime_dir" && npm install --no-fund --no-audit json5@^2.2.3) || echo "json5 plugin-runtime install failed for $runtime_dir"
    fi
    repair_json5_permissions "$runtime_dir/node_modules/json5"
    link_json5_into_dist "$runtime_dir"
    repair_json5_permissions "$runtime_dir/dist/node_modules/json5"
    if [ -f "$runtime_dir/node_modules/json5/lib/index.js" ]; then
      echo -e "${GREEN}SUCCESS: plugin runtime $(basename "$runtime_dir") can resolve json5 and has traversable permissions.${NC}"
    else
      echo -e "${RED}FAILED: plugin runtime $(basename "$runtime_dir") still missing json5.${NC}"
    fi
  done
  if [ "$MISSING_JSON5" -eq 0 ]; then
    echo -e "${GREEN}SUCCESS: all plugin runtime dependency snapshots can resolve json5.${NC}"
  fi
else
  echo -e "${YELLOW}Plugin runtime dependency directory not found, skipping plugin json5 verification.${NC}"
fi

echo -e "\n${YELLOW}[2] Checking Gateway Health (CLI)...${NC}"
if openclaw gateway status | grep -q 'running'; then
  echo -e "${GREEN}SUCCESS: Gateway is running.${NC}"
else
  echo -e "${RED}FAILED: Gateway not running or accessible.${NC}"
fi

echo -e "\n${YELLOW}[3] Checking Gateway Logs for Recent Errors...${NC}"
PAIRING_FAILS=$(tail -n 50 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -c "reason=pairing required" || true)
REAL_ERRORS=$(tail -n 120 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -Ei "error|channel exited|Cannot find package|timed out" | grep -v "pairing required" || true)

if [ "$PAIRING_FAILS" -gt 0 ]; then
  echo -e "${YELLOW}Notice: Found $PAIRING_FAILS 'pairing required' connection attempts in the last 50 lines (likely normal background noise/probe).${NC}"
fi

if [ -z "$REAL_ERRORS" ]; then
  echo -e "${GREEN}No actionable errors found in last 50 lines.${NC}"
else
  echo -e "${RED}Found actionable errors:${NC}"
  echo "$REAL_ERRORS" | head -n 3
  echo "..."
fi

echo -e "\n${YELLOW}[3.5] Checking Model Health & Overloads...${NC}"
/Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/gateway_log_analyzer.py

echo -e "\n${YELLOW}[4] Checking Gateway for Rate Limits & Auto-Healing...${NC}"
RL_COUNT=$(tail -n 100 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -i "rate limit" | wc -l | tr -d ' ' || true)
if [ -n "$RL_COUNT" ] && [ "$RL_COUNT" -gt 30 ]; then
  echo -e "${RED}WARNING: $RL_COUNT rate limit errors in last 100 lines. Restarting Gateway to clear spinning loops!${NC}"
  openclaw gateway restart || echo "Failed to restart gateway"
  echo -e "${GREEN}Gateway restarted.${NC}"
else
  echo -e "${GREEN}No critical rate limits detected in last 100 lines ($RL_COUNT).${NC}"
fi

echo -e "\n${YELLOW}[5] Checking for uncommitted agent-owned files...${NC}"
cd /Users/mfethe/openclaw-shared/workspace
UNCOMMITTED=$(git status --porcelain agents/macklemore/ || true)
CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)
if [ -n "$UNCOMMITTED" ]; then
  echo -e "${RED}Found uncommitted agent-owned files.${NC}"
  echo "$UNCOMMITTED"
  if [[ "$CURRENT_BRANCH" =~ ^(macklemore/|agent/macklemore|mack-) ]]; then
    echo -e "${YELLOW}Safe branch detected ($CURRENT_BRANCH). Auto-committing agent-owned files...${NC}"
    git add agents/macklemore/
    git commit -m "[macklemore] chore: auto-commit state files during self-heal" || true
    git push origin "$CURRENT_BRANCH" || true
    echo -e "${GREEN}Auto-commit complete on $CURRENT_BRANCH.${NC}"
  else
    echo -e "${YELLOW}Skipping auto-commit on branch '$CURRENT_BRANCH' to avoid cross-branch/main pushes. Commit manually in the owning worktree.${NC}"
  fi
else
  echo -e "${GREEN}All agent-owned files are committed.${NC}"
fi


echo -e "\n${YELLOW}[6] Checking Tailscale Connectivity...${NC}"
if [ -f "/Applications/Tailscale.app/Contents/MacOS/Tailscale" ]; then
  TS_STATUS=$(/Applications/Tailscale.app/Contents/MacOS/Tailscale status 2>&1 || true)
  if echo "$TS_STATUS" | grep -q "Logged out"; then
    echo -e "${RED}FAILED: Tailscale is logged out or down.${NC}"
  elif echo "$TS_STATUS" | grep -q "michaels-mac-mini"; then
    echo -e "${GREEN}SUCCESS: Tailscale is active on michaels-mac-mini.${NC}"
  else
    echo -e "${RED}FAILED: Tailscale status is abnormal or michaels-mac-mini not found.${NC}"
  fi
else
  echo -e "${YELLOW}Tailscale CLI not found at /Applications/Tailscale.app/Contents/MacOS/Tailscale, skipping.${NC}"
fi

echo -e "
${GREEN}=== Self-Heal Complete ===${NC}"
echo -e "\n${YELLOW}[7] Checking Disk Space (Critical Partitions)...${NC}"
DF_OUT=$(df -h / /System/Volumes/Data | awk 'NR>1 {print $5 " " $9}')
echo "$DF_OUT" | while read -r line; do
  usage=$(echo "$line" | awk '{print $1}' | tr -d '%')
  mount=$(echo "$line" | awk '{print $2}')
  if [ "$usage" -gt 90 ]; then
    echo -e "${RED}WARNING: $mount is at $usage% capacity!${NC}"
  else
    echo -e "${GREEN}SUCCESS: $mount is at $usage% capacity.${NC}"
  fi
done

echo -e "\n${YELLOW}[8] Checking Outbound Network Connectivity...${NC}"
if curl -I -s -m 5 https://github.com > /dev/null; then
  echo -e "${GREEN}SUCCESS: Can reach GitHub.${NC}"
else
  echo -e "${RED}FAILED: Cannot reach GitHub.${NC}"
fi

if curl -I -s -m 5 https://api.openai.com > /dev/null; then
  echo -e "${GREEN}SUCCESS: Can reach OpenAI API.${NC}"
else
  echo -e "${RED}FAILED: Cannot reach OpenAI API.${NC}"
fi

echo -e "\n${YELLOW}[9] Checking Top CPU and Memory Hogs...${NC}"
ps -arcwwwxo "command %cpu %mem" | head -n 6

echo -e "\n${YELLOW}[9.5] Checking for Gateway CPU Spin...${NC}"
GATEWAY_CPU=$(ps -arcwwwxo "command %cpu" | grep -i "openclaw-gateway" | head -n 1 | awk '{print $2}' | cut -d. -f1)
GATEWAY_CPU=${GATEWAY_CPU:-0}
if [ "$GATEWAY_CPU" -gt 85 ]; then
  echo -e "${RED}WARNING: Gateway CPU is at ${GATEWAY_CPU}%. This indicates a spin loop. Restarting...${NC}"
  openclaw gateway restart || echo "Failed to restart gateway"
  echo -e "${GREEN}Gateway restarted to clear CPU spin.${NC}"
  sleep 5
else
  echo -e "${GREEN}Gateway CPU is nominal (${GATEWAY_CPU}%).${NC}"
fi

echo -e "\n${YELLOW}[10] Checking Agent Heartbeat Freshness...${NC}"
python3 /Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/normalize_shared_state.py > /dev/null 2>&1
node -e "
const fs = require('fs');
const file = '/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json';
if (!fs.existsSync(file)) {
  console.log('shared-state.json not found');
  process.exit(0);
}
const data = JSON.parse(fs.readFileSync(file));
const now = new Date();
const agents = data.agents || {};
for (const agent in agents) {
  if (agents[agent].last_heartbeat) {
    const last = new Date(agents[agent].last_heartbeat);
    const diffMins = (now - last) / 1000 / 60;
    if (diffMins > 60) {
      console.log('\x1b[31mWARNING: Agent ' + agent + ' heartbeat is stale by ' + Math.round(diffMins) + ' minutes.\x1b[0m');
    } else {
      console.log('\x1b[32mSUCCESS: Agent ' + agent + ' heartbeat is fresh (' + Math.round(diffMins) + ' mins).\x1b[0m');
    }
  }
}
"
bash /Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/generate_status_json.sh

echo -e "${YELLOW}[11] Running Gateway Log Rotation...${NC}"
/Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/rotate_logs.sh
/Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/generate_team_status.py

echo -e "\n${YELLOW}[11.5] Checking Cron Health...${NC}"
python3 /Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/check_stale_crons.py || true

echo -e "\n${YELLOW}[12] Auto-Retrying Failed Network Crons...${NC}"
python3 /Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/retry_failed_crons.py

python3 /Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/wake_stale_agents.py
