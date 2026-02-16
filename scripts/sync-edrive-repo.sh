#!/usr/bin/env bash
set -euo pipefail

# sync-edrive-repo.sh
#
# Purpose:
#   EDrive (SMB) repos can be painfully slow for git operations (status, grep, tests).
#   This script rsyncs a target project repo from EDrive to a fast local folder
#   so you can iterate quickly, then push/PR from the local copy.
#
# Usage:
#   ./scripts/sync-edrive-repo.sh <ProjectName> [--dry-run]
#
# Projects:
#   JiraFlow   -> /Volumes/EDrive-1/Projects/jira_agent (fallback: /Volumes/EDrive, ~/EDrive-mount)
#   FermWare   -> /Volumes/EDrive-1/Projects/FermWare (fallback: /Volumes/EDrive, ~/EDrive-mount)
#   NexusOS    -> /Volumes/EDrive-1/Projects/Sanger  (fallback: /Volumes/EDrive, ~/EDrive-mount)
#
# Output:
#   ~/local-repos/<repo-folder>

PROJECT=${1:-}
DRY_RUN=${2:-}

resolve_edrive_root() {
  for p in /Volumes/EDrive-1 /Volumes/EDrive "$HOME/EDrive-mount"; do
    if [ -d "$p" ]; then
      echo "$p"
      return 0
    fi
  done
  echo "$HOME/EDrive-mount"
}

if [[ -z "$PROJECT" || "$PROJECT" == "-h" || "$PROJECT" == "--help" ]]; then
  cat <<'EOF'
Sync a repo from EDrive (SMB) to a fast local folder.

Usage:
  ./scripts/sync-edrive-repo.sh <ProjectName> [--dry-run]

ProjectName:
  JiraFlow | FermWare | NexusOS

Examples:
  ./scripts/sync-edrive-repo.sh JiraFlow
  ./scripts/sync-edrive-repo.sh FermWare --dry-run
EOF
  exit 0
fi

if [[ -n "$DRY_RUN" && "$DRY_RUN" != "--dry-run" ]]; then
  echo "Unknown arg: $DRY_RUN" >&2
  exit 2
fi

SRC=""
DST_BASE="$HOME/local-repos"
DST=""

case "$PROJECT" in
  JiraFlow)
    SRC="$(resolve_edrive_root)/Projects/jira_agent"
    DST="$DST_BASE/jira_agent"
    ;;
  FermWare)
    SRC="$(resolve_edrive_root)/Projects/FermWare"
    DST="$DST_BASE/FermWare"
    ;;
  NexusOS)
    SRC="$(resolve_edrive_root)/Projects/Sanger"
    DST="$DST_BASE/Sanger"
    ;;
  *)
    echo "Unknown project: $PROJECT (expected JiraFlow | FermWare | NexusOS)" >&2
    exit 2
    ;;
esac

if [[ ! -d "$SRC" ]]; then
  echo "Source not found: $SRC" >&2
  echo "Is EDrive mounted? Try: $HOME/scripts/mount_edrive.sh" >&2
  exit 1
fi

mkdir -p "$DST_BASE"

RSYNC_FLAGS=(
  -a
  --delete
  --human-readable
)

# macOS ships an older rsync (2.6.9) that does not support --info=stats2,progress2.
# Prefer modern flags when available, but fall back gracefully.
RSYNC_VERSION_STR="$(rsync --version 2>/dev/null | head -n 1 || true)"
if echo "$RSYNC_VERSION_STR" | grep -Eq 'version 3\.'; then
  RSYNC_FLAGS+=(--info=stats2,progress2)
else
  RSYNC_FLAGS+=(--progress --stats)
fi

RSYNC_FLAGS+=(
  --exclude 'node_modules/'
  --exclude '.venv/'
  --exclude 'venv/'
  --exclude 'dist/'
  --exclude 'build/'
  --exclude '.pytest_cache/'
  --exclude '__pycache__/'
  --exclude '.mypy_cache/'
  --exclude '.ruff_cache/'
)

if [[ "$DRY_RUN" == "--dry-run" ]]; then
  RSYNC_FLAGS+=(--dry-run)
fi

echo "Syncing:"
echo "  from: $SRC"
echo "  to:   $DST"

# Trailing slashes matter for rsync; we want DST to mirror SRC contents.
rsync "${RSYNC_FLAGS[@]}" "$SRC/" "$DST/"

echo "Done. Local repo at: $DST"
