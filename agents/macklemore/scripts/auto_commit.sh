#!/usr/bin/env bash
# Macklemore Auto-Commit - Automatically commit agent-owned files
# Ensures commits land on a macklemore/* branch (never on another agent's branch).
# Run: bash agents/macklemore/scripts/auto_commit.sh
set -euo pipefail

WORKSPACE="/Users/mfethe/openclaw-shared/workspace"
MACKLEMORE_BRANCH="macklemore/agent-state"
cd "$WORKSPACE"

CURRENT_BRANCH=$(git branch --show-current 2>/dev/null || echo "detached")

# Guard: never commit to another agent's branch
if [[ "$CURRENT_BRANCH" != macklemore/* ]]; then
  # Fetch to ensure branch ref exists
  git fetch --quiet origin "$MACKLEMORE_BRANCH" 2>/dev/null || true

  if git show-ref --quiet "refs/remotes/origin/$MACKLEMORE_BRANCH"; then
    git checkout -B "$MACKLEMORE_BRANCH" "origin/$MACKLEMORE_BRANCH" 2>/dev/null
  elif git show-ref --quiet "refs/heads/$MACKLEMORE_BRANCH"; then
    git checkout "$MACKLEMORE_BRANCH" 2>/dev/null
  else
    git checkout -b "$MACKLEMORE_BRANCH" 2>/dev/null
  fi
  echo "ℹ️  Switched from '$CURRENT_BRANCH' to '$MACKLEMORE_BRANCH' for agent-owned commit."
  CURRENT_BRANCH="$MACKLEMORE_BRANCH"
fi

AGENT_FILES="agents/ memory/ MEMORY.md TOOLS.md"
DIRTY=$(git status --porcelain $AGENT_FILES 2>/dev/null | wc -l | tr -d ' ')

if [ "$DIRTY" -gt 0 ]; then
  # Always reset staged index first to prevent pre-commit hook false positives
  # from other agents' files or unrelated staged changes.
  git restore --staged . 2>/dev/null || git reset HEAD 2>/dev/null || true
  git add $AGENT_FILES
  git commit -m "macklemore(auto): commit $DIRTY agent-owned files (pulse check)"
  git push origin "$CURRENT_BRANCH" 2>/dev/null || true
  echo "✅ Auto-committed $DIRTY agent-owned files to $CURRENT_BRANCH."
else
  echo "✅ No agent-owned files needed committing."
fi
