#!/bin/bash
# Sync upstream OpenClaw iOS app changes into our local build
# Run daily via cron or manually

set -e

UPSTREAM="/Users/mfethe/openclaw-shared/workspace/openclaw-upstream"
LOCAL="/Users/mfethe/openclaw-shared/workspace/openclaw-ios"
STATE_FILE="$LOCAL/.last-upstream-sync"

cd "$UPSTREAM"
git fetch origin main 2>/dev/null

LATEST=$(git log --oneline -1 origin/main -- apps/ios apps/shared | cut -d' ' -f1)
LAST_SYNCED=$(cat "$STATE_FILE" 2>/dev/null || echo "none")

if [ "$LATEST" = "$LAST_SYNCED" ]; then
  echo "NO_CHANGES"
  exit 0
fi

# Pull latest
git pull origin main 2>&1

# Show what changed since last sync
echo "=== New iOS commits since last sync ==="
if [ "$LAST_SYNCED" = "none" ]; then
  git log --oneline -20 -- apps/ios apps/shared
else
  git log --oneline "$LAST_SYNCED"..origin/main -- apps/ios apps/shared
fi

# Copy upstream iOS sources to our project
echo "=== Syncing upstream Sources ==="
rsync -av --delete "$UPSTREAM/apps/ios/Sources/" "$LOCAL/Sources/"
rsync -av --delete "$UPSTREAM/apps/shared/OpenClawKit/" "$LOCAL/OpenClawKit/" 2>/dev/null || true
cp "$UPSTREAM/apps/ios/project.yml" "$LOCAL/project.yml.upstream" 2>/dev/null || true

echo "$LATEST" > "$STATE_FILE"
echo "=== Synced to $LATEST ==="
