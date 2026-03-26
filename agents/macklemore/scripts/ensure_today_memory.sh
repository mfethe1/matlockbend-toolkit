#!/bin/bash
TODAY=$(date +'%Y-%m-%d')
WORKSPACE_DIR="/Users/mfethe/openclaw-shared/workspace"
MEMORY_DIR="$WORKSPACE_DIR/memory"
TODAY_FILE="$MEMORY_DIR/today.md"

mkdir -p "$MEMORY_DIR"
if [ ! -s "$TODAY_FILE" ]; then
    echo "# Memory for $TODAY" > "$TODAY_FILE"
    echo "Created or re-initialized $TODAY_FILE"
else
    # Check if the file's title matches today's date
    if ! head -n 1 "$TODAY_FILE" | grep -q "$TODAY"; then
        # File exists but is from a previous day. Rotate it.
        OLD_DATE=$(head -n 1 "$TODAY_FILE" | grep -o -E '[0-9]{4}-[0-9]{2}-[0-9]{2}' || date -r "$TODAY_FILE" +'%Y-%m-%d')
        
        # Avoid overwriting if rotation target already exists
        if [ -f "$MEMORY_DIR/$OLD_DATE.md" ]; then
            OLD_DATE="${OLD_DATE}_$(date +'%H%M%S')"
        fi
        
        mv "$TODAY_FILE" "$MEMORY_DIR/$OLD_DATE.md"
        echo "# Memory for $TODAY" > "$TODAY_FILE"
        echo "Rotated old today.md to $OLD_DATE.md and created new $TODAY_FILE"
    else
        echo "$TODAY_FILE is up to date."
    fi
fi
