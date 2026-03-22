#!/usr/bin/env bash
# cache_coherence.sh — Shell wrapper for cache_coherence.py
# ──────────────────────────────────────────────────────────
# Source this file in heartbeat/cron scripts to get simple
# cache coherence helpers without writing Python inline.
#
# Usage:
#   source cache_coherence.sh
#
#   AGENT_ID="macklemore"
#
#   # At start of heartbeat: pull pending invalidations
#   cache_pull "$AGENT_ID"
#
#   # Before reading a shared file:
#   if cache_is_stale "$AGENT_ID" "BACKLOG.md"; then
#       content=$(cat "$COORDINATION_ROOT/BACKLOG.md")
#       cache_mark_read "$AGENT_ID" "BACKLOG.md"
#   fi
#
#   # After writing a shared file:
#   echo "..." >> "$COORDINATION_ROOT/BACKLOG.md"
#   cache_invalidate "$AGENT_ID" "BACKLOG.md"
#
#   # Print compact status line for heartbeat log
#   cache_report "$AGENT_ID"

CACHE_PY="$(dirname "${BASH_SOURCE[0]}")/cache_coherence.py"

# Resolve coordination root (Edrive → local fallback → workspace)
_cache_coordination_root() {
    if [ -d "/Volumes/Edrive/Projects/agent-coordination" ]; then
        echo "/Volumes/Edrive/Projects/agent-coordination"
    elif [ -d "$HOME/agent_coordination" ]; then
        echo "$HOME/agent_coordination"
    elif [ -d "$HOME/openclaw-shared/workspace" ]; then
        echo "$HOME/openclaw-shared/workspace"
    else
        echo ""
    fi
}
export COORDINATION_ROOT
COORDINATION_ROOT="$(_cache_coordination_root)"

# Pull pending invalidations from NATS at heartbeat start
# Returns count of invalidations processed
cache_pull() {
    local agent_id="${1:?Usage: cache_pull <agent_id>}"
    python3 "$CACHE_PY" --agent "$agent_id" pull 2>/dev/null
}

# Check if a file needs re-reading
# Returns 0 if STALE (needs read), 1 if CURRENT (skip)
# Use in if-statements: if cache_is_stale "$AGENT" "file"; then ...
cache_is_stale() {
    local agent_id="${1:?}"
    local file_key="${2:?}"
    python3 "$CACHE_PY" --agent "$agent_id" check "$file_key" 2>/dev/null
    local rc=$?
    # exit 1 = CURRENT (not stale), exit 0 = CURRENT per CLI, but our check returns:
    # 0 = CURRENT, 1 = STALE
    # Flip for shell if-statement convenience: return 0 = stale (true), 1 = current (false)
    if [ $rc -eq 1 ]; then
        return 0   # stale → condition true
    else
        return 1   # current → condition false
    fi
}

# Mark a file as read at its current on-disk hash
cache_mark_read() {
    local agent_id="${1:?}"
    local file_key="${2:?}"
    python3 "$CACHE_PY" --agent "$agent_id" mark-read "$file_key" 2>/dev/null
}

# Publish an invalidation after writing a file
cache_invalidate() {
    local agent_id="${1:?}"
    local file_key="${2:?}"
    python3 "$CACHE_PY" --agent "$agent_id" invalidate "$file_key" 2>/dev/null
}

# Print compact cache status line
cache_report() {
    local agent_id="${1:?}"
    python3 "$CACHE_PY" --agent "$agent_id" report --compact 2>/dev/null
}

# Print full cache status table
cache_status() {
    local agent_id="${1:?}"
    python3 "$CACHE_PY" --agent "$agent_id" status 2>/dev/null
}

# Reset all cache entries to UNKNOWN (force full re-read next cycle)
cache_reset() {
    local agent_id="${1:?}"
    python3 "$CACHE_PY" --agent "$agent_id" reset 2>/dev/null
}

# ──────────────────────────────────────────────────────────────────────────────
# Convenience: Read a shared file only if stale, mark read, return content
# Usage: content=$(cache_read_if_stale "$AGENT_ID" "BACKLOG.md")
# Returns file content (possibly cached, i.e., empty if current)
# Sets $CACHE_HIT=1 if cache was current, 0 if file was re-read
# ──────────────────────────────────────────────────────────────────────────────
cache_read_if_stale() {
    local agent_id="${1:?}"
    local file_key="${2:?}"
    local full_path="$COORDINATION_ROOT/$file_key"

    if cache_is_stale "$agent_id" "$file_key"; then
        CACHE_HIT=0
        if [ -f "$full_path" ]; then
            cat "$full_path"
            cache_mark_read "$agent_id" "$file_key"
        fi
    else
        CACHE_HIT=1
        # Return nothing — caller should use their prior context
    fi
}
