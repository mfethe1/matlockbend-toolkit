#!/usr/bin/env bash
# loop-kill.sh — cancel a CCR graph loop CLEANLY: SIGINT the whole process group
# (real Ctrl-C semantics), escalate TERM→KILL, then assert zero orphans.
#
# Usage: loop-kill.sh <task-id>
set -euo pipefail
TASK_ID="${1:?usage: loop-kill.sh <task-id>}"
JOBS="$HOME/.ccr-loop/jobs"
JOB="$JOBS/$TASK_ID.json"
[ -f "$JOB" ] || { echo "no such job: $TASK_ID" >&2; exit 1; }

PGID=$(python3 -c "import json;print(json.load(open('$JOB'))['pgid'])")
echo "cancelling group -$PGID (SIGINT)"
kill -INT -- "-$PGID" 2>/dev/null || true
sleep 12
LEFT=$(ps -eo pid=,pgid= | awk -v g="$PGID" '$2==g {print $1}')
if [ -n "$LEFT" ]; then
  echo "escalating SIGTERM to group; survivors: $LEFT"
  kill -TERM -- "-$PGID" 2>/dev/null || true
  sleep 6
  LEFT=$(ps -eo pid=,pgid= | awk -v g="$PGID" '$2==g {print $1}')
fi
if [ -n "$LEFT" ]; then
  echo "escalating SIGKILL to group; survivors: $LEFT"
  kill -9 -- "-$PGID" 2>/dev/null || true
  sleep 2
fi
FINAL=$(ps -eo pid=,pgid= | awk -v g="$PGID" '$2==g {print $1}')
if [ -n "$FINAL" ]; then
  echo "FAIL: group members still alive: $FINAL" >&2; exit 1
fi
python3 - "$JOB" <<'PYEOF'
import json, sys, time
job = json.load(open(sys.argv[1]))
job["status"] = "killed"
job["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
json.dump(job, open(sys.argv[1], "w"), indent=1)
PYEOF
echo "KILLED $TASK_ID — zero orphaned children"
