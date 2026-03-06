#!/bin/bash
LOG_DIR="/Users/mfethe/openclaw-shared/workspace/logs/oracle"
mkdir -p "$LOG_DIR"

echo "Starting Oracle Worker..."
nohup python3 /Users/mfethe/openclaw-shared/workspace/tools/oracle/oracle_worker.py > "$LOG_DIR/oracle_worker.log" 2>&1 &
echo $! > "$LOG_DIR/oracle_worker.pid"

echo "Starting Completion Watcher..."
nohup python3 /Users/mfethe/openclaw-shared/workspace/tools/oracle/completion_watcher.py > "$LOG_DIR/completion_watcher.log" 2>&1 &
echo $! > "$LOG_DIR/completion_watcher.pid"

echo "Oracle system launched in background."
