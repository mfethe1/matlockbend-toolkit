#!/usr/bin/env bash
# Macklemore Auto-Commit - Automatically commit agent-owned files
# Run: bash agents/macklemore/scripts/auto_commit.sh
set -euo pipefail

WORKSPACE="/Users/mfethe/openclaw-shared/workspace"
cd "$WORKSPACE"

AGENT_FILES="agents/ memory/ MEMORY.md TOOLS.md"
DIRTY=$(git status --porcelain $AGENT_FILES 2>/dev/null | wc -l | tr -d ' ')

if [ "$DIRTY" -gt 0 ]; then
  # Extract the dirty file names without git status letters for logging
  git add $AGENT_FILES
  git commit -m "macklemore(auto): commit $DIRTY agent-owned files (pulse check)"
  echo "✅ Auto-committed $DIRTY agent-owned files."
else
  echo "✅ No agent-owned files needed committing."
fi
