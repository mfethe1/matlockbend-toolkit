#!/usr/bin/env bash
set -euo pipefail

# Workspace root relative to script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
REPORT_DIR="$WORKSPACE_ROOT/self_improvement/reports"
mkdir -p "$REPORT_DIR"

cd "$WORKSPACE_ROOT"

# Ensure git repo
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "NO_CHANGE (Not a git repo)"
  exit 0
fi

# Ensure upstream exists (idempotent)
if ! git remote | grep -q upstream; then
  git remote add upstream https://github.com/openclaw/openclaw.git 2>/dev/null || true
fi

# Fetch quietly with timeout (reduced to 10s for resilience)
timeout 10s git fetch upstream --quiet || { echo "NO_CHANGE (Fetch timed out)"; exit 0; }

LOCAL_VER=$(openclaw --version 2>/dev/null || echo "unknown")
LATEST_SHA=$(git log upstream/main -1 --format="%h" 2>/dev/null || echo "unknown")
LATEST_MSG=$(git log upstream/main -1 --format="%s" 2>/dev/null || echo "unknown")

# Get raw log for parsing (last 24h, excludes chore/docs/test unless breaking)
# Format: hash|author|subject
RAW_LOG=$(git log upstream/main --since="24 hours ago" --format="%h|%an|%s" --no-merges)

if [ -z "$RAW_LOG" ]; then
  echo "NO_CHANGE"
  exit 0
fi

# Parse log into categories
FEAT=""
FIX=""
PERF=""
BREAKING=""
OTHER=""

while IFS='|' read -r hash author subject; do
  # Check for breaking change indicator
  if [[ "$subject" == *"!:"* ]] || [[ "$subject" == *"BREAKING CHANGE"* ]]; then
    BREAKING+="- **$hash** ($author): $subject\n"
    continue
  fi

  case "$subject" in
    feat:*) FEAT+="- **$hash** ($author): ${subject#feat: }\n" ;;
    feat\(*\):*) FEAT+="- **$hash** ($author): ${subject#feat(*): }\n" ;;
    fix:*) FIX+="- **$hash** ($author): ${subject#fix: }\n" ;;
    fix\(*\):*) FIX+="- **$hash** ($author): ${subject#fix(*): }\n" ;;
    perf:*) PERF+="- **$hash** ($author): ${subject#perf: }\n" ;;
    perf\(*\):*) PERF+="- **$hash** ($author): ${subject#perf(*): }\n" ;;
    # Ignore chore/docs/style/test/refactor unless explicitly flagged
    chore:*|docs:*|style:*|test:*|refactor:*|build:*|ci:*) ;;
    *) OTHER+="- $hash: $subject\n" ;;
  esac
done <<< "$RAW_LOG"

REPORT_FILE="$REPORT_DIR/upstream-digest-$(date -u +%Y%m%dT%H%M%SZ).md"

{
  echo "# OpenClaw Digest — $(date -u +%Y-%m-%d)"
  echo "**Local:** $LOCAL_VER | **Latest:** $LATEST_SHA"
  echo ""
  
  if [ -n "$BREAKING" ]; then
    echo "## 🚨 BREAKING CHANGES"
    echo -e "$BREAKING"
  fi

  if [ -n "$FEAT" ]; then
    echo "## ✨ Features"
    echo -e "$FEAT" | head -n 10
  fi

  if [ -n "$FIX" ]; then
    echo "## 🐛 Fixes"
    echo -e "$FIX" | head -n 10
  fi

  if [ -n "$PERF" ]; then
    echo "## ⚡ Performance"
    echo -e "$PERF" | head -n 5
  fi
} > "$REPORT_FILE"

# Output summary if any meaningful changes found
if [ -n "$BREAKING" ] || [ -n "$FEAT" ] || [ -n "$FIX" ] || [ -n "$PERF" ]; then
  echo "NEW_COMMITS found in $REPORT_FILE"
  cat "$REPORT_FILE"
else
  echo "NO_CHANGE (Only chores/docs/tests)"
fi
