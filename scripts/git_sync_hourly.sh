#!/usr/bin/env bash
set -euo pipefail

WORKDIR="/Users/mfethe/openclaw-shared/workspace"
LOCKDIR="/tmp/openclaw_git_sync.lock"

if ! mkdir "$LOCKDIR" 2>/dev/null; then
  echo "git sync already running"
  exit 0
fi
trap 'rmdir "$LOCKDIR" >/dev/null 2>&1 || true' EXIT

cd "$WORKDIR"

if ! git diff --quiet || ! git diff --cached --quiet; then
  # Exclude nested git repositories from parent-repo staging.
  git add -A -- . \
    ':(exclude)bidcraft/**' \
    ':(exclude)buildbid/**' \
    ':(exclude)fumemory/**' \
    ':(exclude)projects/bidcraft/**'
  git commit -m "auto-sync: $(date -u +%Y-%m-%dT%H:%M:%SZ)" || true
fi

git pull --rebase origin main
git push origin main

echo "git sync ok"
