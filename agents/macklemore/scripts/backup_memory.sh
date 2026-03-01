#!/bin/bash
# Backup MEMORY.md before sync operations to prevent corruption during outages
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="$HOME/.openclaw/backups/memory"
mkdir -p "$BACKUP_DIR"

if [ -f "MEMORY.md" ]; then
    cp "MEMORY.md" "$BACKUP_DIR/MEMORY_${TIMESTAMP}.md"
    # Keep only last 5 backups
    ls -dt "$BACKUP_DIR"/MEMORY_*.md | tail -n +6 | xargs rm -f 2>/dev/null
    echo "Backed up MEMORY.md to $BACKUP_DIR/MEMORY_${TIMESTAMP}.md"
else
    echo "No MEMORY.md found in current directory."
fi
