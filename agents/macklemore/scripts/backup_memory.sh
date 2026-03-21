#!/bin/bash
# Backup MEMORY.md and the memory/ directory before sync operations to prevent corruption
set -e

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="$HOME/.openclaw/backups/memory_full"
mkdir -p "$BACKUP_DIR"
ARCHIVE_PATH="$BACKUP_DIR/memory_backup_${TIMESTAMP}.tar.gz"

cd /Users/mfethe/openclaw-shared/workspace

# Find files/dirs to backup
FILES_TO_BACKUP=""
[ -f "MEMORY.md" ] && FILES_TO_BACKUP="MEMORY.md "
[ -d "memory" ] && FILES_TO_BACKUP="${FILES_TO_BACKUP}memory "

if [ -n "$FILES_TO_BACKUP" ]; then
    tar -czf "$ARCHIVE_PATH" $FILES_TO_BACKUP
    echo "Backed up $FILES_TO_BACKUP to $ARCHIVE_PATH"
    
    # Keep last 14 backups (2 weeks if run daily, or ~7 days if run 2x daily)
    ls -dt "$BACKUP_DIR"/memory_backup_*.tar.gz 2>/dev/null | tail -n +15 | xargs rm -f
    echo "Pruned old backups."
else
    echo "No MEMORY.md or memory/ directory found in workspace."
fi
