#!/bin/bash
# WhatsApp Cooldown Checker - MANDATORY before any WhatsApp message

AGENT_NAME="Macklemore"
for p in /Volumes/EDrive-1/Projects/agent-coordination/whatsapp-cooldown.json /Volumes/EDrive/Projects/agent-coordination/whatsapp-cooldown.json "$HOME/EDrive-mount/Projects/agent-coordination/whatsapp-cooldown.json"; do
  if [ -f "$p" ]; then
    COOLDOWN_FILE="$p"
    break
  fi
done
COOLDOWN_FILE="${COOLDOWN_FILE:-/Volumes/EDrive-1/Projects/agent-coordination/whatsapp-cooldown.json}"
COOLDOWN_MINUTES=30

# Check if EDrive is mounted
if [ ! -f "$COOLDOWN_FILE" ]; then
    echo "❌ ERROR: EDrive not mounted or cooldown file missing"
    echo "Mount EDrive first: ./scripts/mount_edrive.sh (defaults /Volumes/EDrive). Canonical shared location should be /Volumes/EDrive-1."
    exit 1
fi

# Get last message timestamp for this agent
LAST_MSG=$(jq -r ".last_messages.$AGENT_NAME // null" "$COOLDOWN_FILE")

if [ "$LAST_MSG" = "null" ] || [ -z "$LAST_MSG" ]; then
    echo "✅ OK: No previous WhatsApp message recorded"
    echo "Remember to update cooldown file AFTER sending!"
    exit 0
fi

# Calculate time difference
LAST_EPOCH=$(date -j -f "%Y-%m-%dT%H:%M:%S%z" "$LAST_MSG" "+%s" 2>/dev/null)
NOW_EPOCH=$(date "+%s")
DIFF_MINUTES=$(( (NOW_EPOCH - LAST_EPOCH) / 60 ))

if [ $DIFF_MINUTES -lt $COOLDOWN_MINUTES ]; then
    REMAINING=$(( COOLDOWN_MINUTES - DIFF_MINUTES ))
    echo "❌ BLOCKED: Last message was $DIFF_MINUTES minutes ago"
    echo "❌ Must wait $REMAINING more minutes (30 min cooldown enforced)"
    echo "❌ Last message: $LAST_MSG"
    exit 1
else
    echo "✅ OK: Last message was $DIFF_MINUTES minutes ago (>$COOLDOWN_MINUTES min)"
    echo "Remember to update cooldown file AFTER sending!"
    exit 0
fi
