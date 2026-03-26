#!/bin/bash
TODAY=$(date +'%Y-%m-%d')
WORKSPACE_DIR="/Users/mfethe/openclaw-shared/workspace"
MEMORY_DIR="$WORKSPACE_DIR/memory"
TODAY_FILE="$MEMORY_DIR/today.md"
MEMU_API="http://localhost:8000"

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
        ROTATED_FILE="$MEMORY_DIR/$OLD_DATE.md"
        if [ -f "$ROTATED_FILE" ]; then
            OLD_DATE="${OLD_DATE}_$(date +'%H%M%S')"
            ROTATED_FILE="$MEMORY_DIR/$OLD_DATE.md"
        fi
        
        mv "$TODAY_FILE" "$ROTATED_FILE"
        echo "# Memory for $TODAY" > "$TODAY_FILE"
        echo "Rotated old today.md to $OLD_DATE.md and created new $TODAY_FILE"
        
        # Auto-ingest into memU
        CONTENT=$(cat "$ROTATED_FILE" | jq -Rs .)
        curl -s -X POST "$MEMU_API/memories" \
          -H "Content-Type: application/json" \
          -H "X-API-Key: ${MEMU_API_KEY:-dev_key}" \
          -d "{\"content\": $CONTENT, \"memory_type\": \"daily_log\", \"agent_id\": \"macklemore\", \"metadata\": {\"date\": \"$OLD_DATE\", \"source\": \"rotated_today_md\"}}" > /dev/null
        echo "Ingested $OLD_DATE into memU."
    else
        echo "$TODAY_FILE is up to date."
    fi
fi
