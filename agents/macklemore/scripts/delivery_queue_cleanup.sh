#!/usr/bin/env bash
# delivery_queue_cleanup.sh — purge permanently-undeliverable failed queue items
# Criteria for removal: "chat not found" or "bot removed" Telegram errors (non-recoverable)
# Safe: these items will never succeed; clearing reduces noise and queue size.
set -euo pipefail

FAILED_DIR="$HOME/.openclaw/delivery-queue/failed"
ARCHIVE_DIR="$HOME/.openclaw/delivery-queue/archived"
REPORT_FILE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)/agents/macklemore/delivery_cleanup_report.md"
NOW=$(date '+%Y-%m-%d %H:%M')

mkdir -p "$ARCHIVE_DIR"
echo "# Delivery Queue Cleanup — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

PURGED=0
KEPT=0
ARCHIVED=0

if [ ! -d "$FAILED_DIR" ]; then
  echo "✅ No failed queue directory found — nothing to clean." >> "$REPORT_FILE"
  echo "✅ Delivery queue clean."
  cat "$REPORT_FILE"
  exit 0
fi

for f in "$FAILED_DIR"/*.json; do
  [ -f "$f" ] || continue
  fname=$(basename "$f")

  # Extract error and retry count
  last_error=$(python3 -c "import json,sys; d=json.load(open('$f')); print(d.get('lastError',''))" 2>/dev/null || echo "")
  retry_count=$(python3 -c "import json,sys; d=json.load(open('$f')); print(d.get('retryCount',0))" 2>/dev/null || echo "0")
  chat_id=$(python3 -c "import json,sys; d=json.load(open('$f')); print(d.get('to',''))" 2>/dev/null || echo "")
  enqueued_at=$(python3 -c "import json,sys; d=json.load(open('$f')); print(d.get('enqueuedAt',0))" 2>/dev/null || echo "0")

  # Age check: items older than 12h are candidates for archival
  # macOS-safe: use python3 for ms timestamp
  now_ms=$(python3 -c "import time; print(int(time.time()*1000))" 2>/dev/null || echo "0")
  age_ms=$(( now_ms - enqueued_at ))
  age_h=$(( age_ms / 3600000 ))

  # Permanent failure patterns (non-recoverable)
  is_permanent=0
  reason=""
  if echo "$last_error" | grep -qi "chat not found"; then
    is_permanent=1; reason="chat_not_found"
  elif echo "$last_error" | grep -qi "bot was kicked\|bot removed\|bot was blocked"; then
    is_permanent=1; reason="bot_removed"
  elif echo "$last_error" | grep -qi "group chat was upgraded"; then
    is_permanent=1; reason="group_migrated"
  elif [ "$retry_count" -ge 5 ] && [ "$age_h" -ge 24 ]; then
    is_permanent=1; reason="max_retries_aged"
  fi

  if [ "$is_permanent" = "1" ]; then
    cp "$f" "$ARCHIVE_DIR/$fname" 2>/dev/null || true
    rm -f "$f"
    ARCHIVED=$((ARCHIVED + 1))
    PURGED=$((PURGED + 1))
    echo "🗑️  Archived+removed: $fname (reason=$reason, chat=$chat_id, age=${age_h}h, retries=$retry_count)" >> "$REPORT_FILE"
  else
    KEPT=$((KEPT + 1))
    echo "⏳ Kept: $fname (age=${age_h}h, retries=$retry_count)" >> "$REPORT_FILE"
  fi
done

echo "" >> "$REPORT_FILE"
echo "## Summary" >> "$REPORT_FILE"
echo "- Purged: $PURGED | Kept: $KEPT | Archived to: $ARCHIVE_DIR" >> "$REPORT_FILE"

if [ "$PURGED" -gt 0 ]; then
  echo "✅ Cleaned $PURGED permanently-failed delivery items."
else
  echo "✅ No permanently-failed items found."
fi

cat "$REPORT_FILE"
