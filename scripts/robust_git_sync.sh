#!/bin/bash

# Robust Git Sync Script
# Usage: ./robust_git_sync.sh <repo_path>

REPO_PATH="${1:-.}"
LOG_FILE="/Users/mfethe/.openclaw/logs/git_sync.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

log() {
    echo "[$TIMESTAMP] $1" >> "$LOG_FILE"
}

if [ ! -d "$REPO_PATH/.git" ]; then
    log "ERROR: $REPO_PATH is not a git repository."
    exit 1
fi

cd "$REPO_PATH" || exit 1

# Check for uncommitted changes
if [[ -n $(git status -s) ]]; then
    log "INFO: Uncommitted changes detected. Committing..."
    git add .
    git commit -m "Auto-sync: $TIMESTAMP" >> "$LOG_FILE" 2>&1
fi

# Pull with rebase
log "INFO: Pulling changes..."
if output=$(git pull --rebase 2>&1); then
    log "SUCCESS: Pull successful."
else
    log "ERROR: Pull failed: $output"
    exit 1
fi

# Push
log "INFO: Pushing changes..."
if output=$(git push 2>&1); then
    log "SUCCESS: Push successful."
else
    log "ERROR: Push failed: $output"
    exit 1
fi

log "DONE: Sync complete."
exit 0
