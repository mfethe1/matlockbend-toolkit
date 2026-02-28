#!/usr/bin/env bash
set -euo pipefail

# Ensure we're in the right directory
cd "$(dirname "$0")/../../.."

EDRIVE_PATH="/Volumes/Edrive/Projects/agent-coordination"
LOCAL_PATH="$HOME/agent_coordination"
WORKSPACE_PATH="$PWD"

# Sync shared-state.json
if [ -f "$EDRIVE_PATH/shared-state.json" ]; then
  echo "Syncing shared-state.json from Edrive..."
  cp "$EDRIVE_PATH/shared-state.json" "$LOCAL_PATH/shared-state.json" 2>/dev/null || true
  cp "$EDRIVE_PATH/shared-state.json" "$WORKSPACE_PATH/shared-state.json" 2>/dev/null || true
elif [ -f "$LOCAL_PATH/shared-state.json" ]; then
  echo "Edrive missing, syncing from local mirror..."
  cp "$LOCAL_PATH/shared-state.json" "$WORKSPACE_PATH/shared-state.json" 2>/dev/null || true
fi

# Sync active-context.md
if [ -f "$EDRIVE_PATH/active-context.md" ]; then
  echo "Syncing active-context.md from Edrive..."
  cp "$EDRIVE_PATH/active-context.md" "$LOCAL_PATH/active-context.md" 2>/dev/null || true
  cp "$EDRIVE_PATH/active-context.md" "$WORKSPACE_PATH/active-context.md" 2>/dev/null || true
elif [ -f "$LOCAL_PATH/active-context.md" ]; then
  echo "Edrive missing, syncing from local mirror..."
  cp "$LOCAL_PATH/active-context.md" "$WORKSPACE_PATH/active-context.md" 2>/dev/null || true
fi

echo "Shared state sync complete."
