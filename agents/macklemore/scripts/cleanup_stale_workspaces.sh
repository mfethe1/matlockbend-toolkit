#!/usr/bin/env bash
# cleanup_stale_workspaces.sh - Remove stale sub-agent workspace dirs older than 7 days
# Safe: only deletes workspace-*sub-*, workspace-*-h[0-9]*, workspace.bak-*, and temp agent workspaces

OPENCLAW_DIR="$HOME/.openclaw"
MAX_AGE_DAYS=7
DRY_RUN="${1:-}"
FREED=0
COUNT=0

# Patterns for stale sub-agent workspaces (NOT main agent workspaces like workspace-macklemore)
PATTERNS=(
  "workspace-agent-*-sub-*"
  "workspace-sub-*"
  "workspace.bak-*"
  "workspace-openai-codex-*"
  "workspace-google-*"
  "workspace-anthropic-*"
)

for pattern in "${PATTERNS[@]}"; do
  for dir in "$OPENCLAW_DIR"/$pattern; do
    [ -d "$dir" ] || continue
    # Check age
    age_days=$(( ( $(date +%s) - $(stat -f '%m' "$dir") ) / 86400 ))
    if [ "$age_days" -ge "$MAX_AGE_DAYS" ]; then
      size=$(du -sm "$dir" 2>/dev/null | cut -f1)
      FREED=$((FREED + size))
      COUNT=$((COUNT + 1))
      if [ "$DRY_RUN" = "--dry-run" ]; then
        echo "[DRY-RUN] Would remove: $dir (${age_days}d old, ${size}MB)"
      else
        echo "Removing: $dir (${age_days}d old, ${size}MB)"
        rm -rf "$dir"
      fi
    fi
  done
done

echo "Cleanup: removed $COUNT dirs, freed ${FREED}MB"
