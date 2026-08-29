#!/usr/bin/env bash
# loop-launch.sh — start a CCR graph-engineering loop (a Claude Code session on
# qtoken/zai models) with full lifecycle bookkeeping per claude-session-lifecycle.
#
# Usage:
#   loop-launch.sh <task-id> <workdir> <prompt> [model]
#   model defaults to qtoken/qwen3.8-max (also: qtoken/deepseek-v4-pro-0813, zai/glm-5.3)
#
# Creates:  ~/.ccr-loop/jobs/<task-id>.json   (registry + heartbeat + acceptance)
#           ~/.ccr-loop/logs/<task-id>/       (stream-json + stderr + pid + pgid)
#
# The session runs in its OWN process group so cancellation is clean
# (kill the group, not the wrapper PID — see ccr-graph/README.md).
set -euo pipefail

TASK_ID="${1:?usage: loop-launch.sh <task-id> <workdir> <prompt> [model]}"
WORKDIR="${2:?workdir required}"
PROMPT="${3:?prompt required}"
MODEL="${4:-qtoken/qwen3.8-max}"

HOME_DIR="$HOME"
JOBS="$HOME_DIR/.ccr-loop/jobs"
LOGS="$HOME_DIR/.ccr-loop/logs/$TASK_ID"
mkdir -p "$JOBS" "$LOGS"

if [ -f "$JOBS/$TASK_ID.json" ] && [ "$(python3 -c "import json;print(json.load(open('$JOBS/$TASK_ID.json')).get('status'))" 2>/dev/null)" = "running" ]; then
  echo "task $TASK_ID already running — refusing to double-spawn (idempotent claim)" >&2
  exit 1
fi

WRAPPER="$HOME_DIR/.claude-code-router/bin/ccr-claude-code-wrapper-default-claude-code"
[ -x "$WRAPPER" ] || { echo "wrapper missing: $WRAPPER — run ccr-graph/bootstrap-ccr.sh" >&2; exit 1; }

cd "$WORKDIR"

# launch in a new session/process group via python fork+setsid
python3 - "$WRAPPER" "$MODEL" "$LOGS/stream.jsonl" "$PROMPT" <<'PYEOF'
import os, sys
wrapper, model, logpath, prompt = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
pid = os.fork()
if pid == 0:
    os.setsid()                      # new process group → clean Ctrl-C semantics
    fd = os.open(logpath, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.dup2(fd, 1); os.dup2(fd, 2)
    os.execv(wrapper, [wrapper, "-p", prompt,
        "--model", model,
        "--permission-mode", "bypassPermissions",
        "--output-format", "stream-json", "--verbose", "--max-turns", "60"])
else:
    print(pid)
PYEOF

sleep 4
MAIN_PID=$(pgrep -f "$MODEL.*max-turns 60" | head -1 || true)
if [ -z "$MAIN_PID" ]; then echo "launch failed — check $LOGS/stream.jsonl" >&2; exit 1; fi
PGID=$(ps -o pgid= -p "$MAIN_PID" | tr -d ' ')
echo "$MAIN_PID" > "$LOGS/pid"
echo "$PGID"     > "$LOGS/pgid"

NOW=$(date -u +%Y-%m-%dT%H:%M:%SZ)
python3 - "$JOBS/$TASK_ID.json" "$TASK_ID" "$WORKDIR" "$MODEL" "$NOW" "$MAIN_PID" "$PGID" <<'PYEOF'
import json, sys, os
path, task, workdir, model, now, pid, pgid = sys.argv[1:]
job = {
  "task_id": task, "workdir": workdir, "model": model,
  "pid": int(pid), "pgid": int(pgid),
  "status": "running",
  "started_at": now, "heartbeat_at": now, "check_ins": 0, "stale_strikes": 0,
  "log": os.path.expanduser(f"~/.ccr-loop/logs/{task}/stream.jsonl"),
}
json.dump(job, open(path, "w"), indent=1)
PYEOF

echo "LAUNCHED $TASK_ID pid=$MAIN_PID pgid=$PGID model=$MODEL workdir=$WORKDIR"
