#!/bin/bash
# self_improvement/scripts/sync_agents.sh
# Syncs the living intelligence framework across all agents and notifies the team.

WORKSPACE="/Users/mfethe/openclaw-shared/workspace"
FRAMEWORK_DIR="$WORKSPACE/self_improvement"
LOG_FILE="$FRAMEWORK_DIR/logs/sync.log"

mkdir -p "$FRAMEWORK_DIR/logs"

echo "[$(date)] Syncing framework changes..." >> "$LOG_FILE"

# 1. Update SQLite DB permissions
chmod 666 "$FRAMEWORK_DIR/tasks.db"

# 2. Generate Human-Readable Markdown Snapshot from DB
# Prefer venv python if available (for psycopg2 support)
VENV_PYTHON="$FRAMEWORK_DIR/harness/mem0_prototype/venv/bin/python3"
if [ -f "$VENV_PYTHON" ]; then
    PYTHON_CMD="$VENV_PYTHON"
else
    PYTHON_CMD="python3"
fi

# Force sqlite so the snapshot always reflects the shared tasks.db file (avoid env-dependent Postgres).
MEMU_DB_TYPE=sqlite $PYTHON_CMD "$FRAMEWORK_DIR/scripts/task_manager.py" list --format markdown --status pending > "$FRAMEWORK_DIR/CURRENT_TASKS.md"

# 3. Notify team via Telegram
# Using OpenClaw internal message tool (handled by the agent running this script)
echo "Framework synced. Snapshot generated in CURRENT_TASKS.md."
