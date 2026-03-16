#!/usr/bin/env bash
# Macklemore - Unified Pulse Runner
# Runs all diagnostic scripts and produces a combined report.
# Usage: bash agents/macklemore/scripts/run_all.sh [--force]
set -euo pipefail

FORCE_RUN=0
if [[ "${1:-}" == "--force" ]]; then
  FORCE_RUN=1
fi

WORKSPACE="/Users/mfethe/openclaw-shared/workspace"
REPORT="$WORKSPACE/agents/macklemore/combined_report.md"
NOW=$(date '+%Y-%m-%d %H:%M')
FAILED_COUNT=0
FAILED_SCRIPTS=()
LOCK_DIR="/tmp/macklemore-run-all.lock"
LOCK_PID_FILE="$LOCK_DIR/pid"
LOCK_STARTED_FILE="$LOCK_DIR/started_epoch"
LAST_RUN_FILE="/tmp/macklemore-run-all.last"
MIN_INTERVAL_SEC=1200
MAX_LOCK_AGE_SEC=3600

# Prevent duplicate overlapping runs from cron bursts.
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  # Recover from stale locks (e.g., hard-killed previous run).
  existing_pid=""
  existing_started="0"
  if [ -f "$LOCK_PID_FILE" ]; then
    existing_pid=$(cat "$LOCK_PID_FILE" 2>/dev/null || echo "")
  fi
  if [ -f "$LOCK_STARTED_FILE" ]; then
    existing_started=$(cat "$LOCK_STARTED_FILE" 2>/dev/null || echo "0")
  fi
  now_epoch=$(date +%s)
  lock_age=$((now_epoch - existing_started))

  if { [ -n "$existing_pid" ] && ! kill -0 "$existing_pid" 2>/dev/null; } || [ "$lock_age" -gt "$MAX_LOCK_AGE_SEC" ]; then
    rm -rf "$LOCK_DIR"
    mkdir "$LOCK_DIR"
    echo "ℹ️ recovered stale run_all lock (pid=${existing_pid:-unknown}, age=${lock_age}s)"
  else
    echo "ℹ️ run_all already in progress; skipping duplicate invocation"
    exit 0
  fi
fi

echo $$ > "$LOCK_PID_FILE"
date +%s > "$LOCK_STARTED_FILE"

cleanup_lock() {
  rm -rf "$LOCK_DIR" 2>/dev/null || true
}
trap cleanup_lock EXIT

# Rate-limit repeated invocations (e.g., duplicate cron deliveries).
if [ "$FORCE_RUN" -eq 0 ] && [ -f "$LAST_RUN_FILE" ]; then
  last_run_epoch=$(cat "$LAST_RUN_FILE" 2>/dev/null || echo 0)
  now_epoch=$(date +%s)
  elapsed=$((now_epoch - last_run_epoch))
  if [ "$elapsed" -lt "$MIN_INTERVAL_SEC" ]; then
    echo "ℹ️ run_all ran ${elapsed}s ago (<${MIN_INTERVAL_SEC}s); skipping"
    echo "ℹ️ use --force to bypass cooldown"
    exit 0
  fi
fi

cd "$WORKSPACE"

date +%s > "$LAST_RUN_FILE"

echo "# Combined Pulse Report — $NOW" > "$REPORT"
echo "" >> "$REPORT"
echo "- run_mode: ${MACKLEMORE_RUN_MODE:-hourly}" >> "$REPORT"
echo "" >> "$REPORT"

run_script() {
  local script="$1"
  local output_file="$2"
  local timeout_sec="${3:-45}"
  local max_attempts="${4:-2}"
  local name=$(basename "$script" .sh)
  local attempts=0
  local log_file
  log_file=$(mktemp -t "${name}.XXXX.log")
  trap 'rm -f "$log_file"' RETURN

  echo "---" >> "$REPORT"
  echo "## $name" >> "$REPORT"
  echo "" >> "$REPORT"

  run_with_timeout() {
    if command -v timeout >/dev/null 2>&1; then
      timeout "$timeout_sec" bash "$script"
    elif command -v gtimeout >/dev/null 2>&1; then
      gtimeout "$timeout_sec" bash "$script"
    else
      # Portable timeout fallback for macOS hosts without coreutils timeout.
      python3 - "$timeout_sec" "$script" <<'PY'
import subprocess, sys

timeout = int(sys.argv[1])
script = sys.argv[2]
try:
    result = subprocess.run(["bash", script], timeout=timeout)
    sys.exit(result.returncode)
except subprocess.TimeoutExpired:
    sys.stderr.write(f"timeout after {timeout}s: {script}\n")
    sys.exit(124)
PY
    fi
  }

  until run_with_timeout 2>&1 | tee "$log_file"; do
    attempts=$((attempts + 1))
    if [ "$attempts" -ge "$max_attempts" ]; then
      echo "⚠️  $name failed after $max_attempts attempts (timeout=${timeout_sec}s)" >> "$REPORT"
      if [ -s "$log_file" ]; then
        echo "" >> "$REPORT"
        echo "Failure tail:" >> "$REPORT"
        echo '```' >> "$REPORT"
        tail -n 40 "$log_file" >> "$REPORT"
        echo '```' >> "$REPORT"
      fi
      echo "" >> "$REPORT"
      FAILED_COUNT=$((FAILED_COUNT + 1))
      FAILED_SCRIPTS+=("$name")
      return
    fi
    sleep 1
  done

  if [ -f "$output_file" ]; then
    tail -n +3 "$output_file" >> "$REPORT"
  else
    echo "_No report file found_" >> "$REPORT"
  fi
  echo "" >> "$REPORT"
}

RUN_MODE="${MACKLEMORE_RUN_MODE:-hourly}"
if [ "$RUN_MODE" = "hourly" ]; then
  DEFAULT_TIMEOUT=35
  DEFAULT_ATTEMPTS=1
  RUN_MEMORY_AUDIT=0
else
  DEFAULT_TIMEOUT=60
  DEFAULT_ATTEMPTS=2
  RUN_MEMORY_AUDIT=1
fi

run_script "agents/macklemore/scripts/check_oauth_health.sh" "agents/macklemore/oauth_alerts.json" "$DEFAULT_TIMEOUT" "$DEFAULT_ATTEMPTS"
run_script "agents/macklemore/scripts/pulse_check.sh" "agents/macklemore/pulse_report.md" "$DEFAULT_TIMEOUT" "$DEFAULT_ATTEMPTS"
run_script "agents/macklemore/scripts/cron_health_check.sh" "agents/macklemore/cron_health_report.md" "$DEFAULT_TIMEOUT" "$DEFAULT_ATTEMPTS"
run_script "agents/macklemore/scripts/memu_health_check.sh" "agents/macklemore/memu_health_report.md" "$DEFAULT_TIMEOUT" "$DEFAULT_ATTEMPTS"
if [ "$RUN_MEMORY_AUDIT" -eq 1 ]; then
  run_script "agents/macklemore/scripts/memory_audit.sh" "agents/macklemore/memory_audit_report.md" "$DEFAULT_TIMEOUT" "$DEFAULT_ATTEMPTS"
fi
run_script "agents/macklemore/scripts/cron_retry_autofix.sh" "agents/macklemore/cron_retry_report.md" "$DEFAULT_TIMEOUT" "$DEFAULT_ATTEMPTS"
run_script "agents/macklemore/scripts/delivery_queue_cleanup.sh" "agents/macklemore/delivery_cleanup_report.md" "$DEFAULT_TIMEOUT" "$DEFAULT_ATTEMPTS"

echo "---" >> "$REPORT"
if [ "$FAILED_COUNT" -eq 0 ]; then
  echo "✅ Summary: all diagnostic scripts passed" >> "$REPORT"
else
  echo "❌ Summary: $FAILED_COUNT diagnostic script(s) failed: ${FAILED_SCRIPTS[*]}" >> "$REPORT"
fi
echo "_Generated by run_all.sh_" >> "$REPORT"

echo "✅ Combined report: $REPORT"

# LLM error spike monitor
bash agents/macklemore/scripts/llm_error_monitor.sh --alert --threshold 15

# Update rate-limit history for trend tracking
python3 agents/macklemore/scripts/rate_limit_history.py 2>/dev/null || true

# Generate infra_status.json for other agents to consume
bash agents/macklemore/scripts/generate_status_json.sh

# Auto-commit agent files now that reports + status are generated
bash agents/macklemore/scripts/auto_commit.sh

if [ "$FAILED_COUNT" -gt 0 ]; then
  echo "❌ run_all completed with $FAILED_COUNT failure(s): ${FAILED_SCRIPTS[*]}" >&2
  exit 1
fi
