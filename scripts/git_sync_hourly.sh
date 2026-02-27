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
  # Exclude all nested git repositories / submodules from parent-repo staging.
  git add -A -- . \
    ':!bidcraft' \
    ':!buildbid' \
    ':!fumemory' \
    ':!projects/bidcraft' \
    ':!fermware_local' \
    ':!seo-social-app' \
    ':!openclaw-presence-mesh' \
    ':!openclaw-upstream' \
    ':!consultancy-saas' \
    ':!jira_agent_local'
  git commit -m "auto-sync: $(date -u +%Y-%m-%dT%H:%M:%SZ)" || true
fi

# Use merge (not rebase) to avoid recurring conflicts across diverged agent commits
git pull --no-rebase -X theirs origin main || {
    echo "git pull failed"
    exit 1
}

# Fail-fast timeout for non-interactive push to avoid cron hangs
export GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=10"
if command -v timeout >/dev/null 2>&1; then
    timeout 60 git push origin main || {
        echo "git push failed or timed out"
        exit 1
    }
else
    # Fallback if timeout command is missing (macOS without coreutils)
    git push origin main || {
        echo "git push failed"
        exit 1
    }
fi

echo "git sync ok"
