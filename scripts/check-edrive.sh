#!/bin/bash
EDRIVE_PATH="/Volumes/Edrive/Projects/agent-coordination/BACKLOG.md"
LOCAL_PATH="/Users/mfethe/agent_coordination/BACKLOG.md"

if [ -f "$EDRIVE_PATH" ]; then
    echo "✅ Edrive is mounted and BACKLOG.md is accessible."
    exit 0
elif [ -f "$LOCAL_PATH" ]; then
    echo "⚠️ Edrive unavailable, using local fallback."
    exit 0
else
    echo "❌ CRITICAL: Both Edrive and local fallback are missing BACKLOG.md!"
    exit 1
fi
