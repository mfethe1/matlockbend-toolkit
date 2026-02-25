#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
LOG_DIR="${BASE_DIR}/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/content-analytics-$(date +%F).log"

YOUTUBE_CHANNEL_ID="${YOUTUBE_CHANNEL_ID:-}"
X_HANDLE="${X_HANDLE:-}"
INSTAGRAM_ACCOUNT_ID="${INSTAGRAM_ACCOUNT_ID:-}"

run_one() {
  "$@" | tee -a "$LOG_FILE"
}

# YouTube daily snapshot
if [[ -n "$YOUTUBE_CHANNEL_ID" ]]; then
  run_one "$PYTHON" "$BASE_DIR/youtube_analytics.py" collect --channel-id "$YOUTUBE_CHANNEL_ID"
else
  echo "Skipping YouTube collect: YOUTUBE_CHANNEL_ID not set" | tee -a "$LOG_FILE"
fi

# X/Twitter daily snapshot
run_one "$PYTHON" "$BASE_DIR/x_analytics.py" collect --handle "${X_HANDLE:-@$(whoami)}"

# Instagram daily snapshot
run_one "$PYTHON" "$BASE_DIR/instagram_analytics.py" collect --account-id "$INSTAGRAM_ACCOUNT_ID"

# Merge into rolling catalog (90-day)
run_one "$PYTHON" "$BASE_DIR/content_pipeline.py" refresh-catalog --days 90

# Draft morning briefing
run_one "$PYTHON" "$BASE_DIR/content_daily_briefing.py" --days 1 --top 12

exit 0
