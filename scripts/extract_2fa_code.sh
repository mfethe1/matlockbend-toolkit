#!/bin/bash
# 2FA Code Extractor from iMessage/SMS
# Reads recent messages and extracts verification codes

set -euo pipefail

# Defaults
LIMIT=20
MAX_AGE_MINUTES=""
SENDER=""
VERBOSE=0

usage() {
    cat <<EOF
Usage: $0 [options]

Extract 2FA/verification codes from recent iMessages/SMS

Options:
    --limit N           Number of recent messages to check (default: 20)
    --sender HANDLE     Filter by sender (phone/email)
    --max-age MINS      Only consider messages from last N minutes
    --verbose           Show debug output
    -h, --help          Show this help

Examples:
    $0
    $0 --sender "+14155551212" --max-age 5
    $0 --limit 50 --verbose

Output:
    Prints the extracted code (6-8 digits) to stdout, or exits with code 1 if none found
EOF
    exit 0
}

# Parse args
while [[ $# -gt 0 ]]; do
    case $1 in
        --limit)
            LIMIT="$2"
            shift 2
            ;;
        --sender)
            SENDER="$2"
            shift 2
            ;;
        --max-age)
            MAX_AGE_MINUTES="$2"
            shift 2
            ;;
        --verbose)
            VERBOSE=1
            shift
            ;;
        -h|--help)
            usage
            ;;
        *)
            echo "Unknown option: $1" >&2
            usage
            ;;
    esac
done

debug() {
    if [[ $VERBOSE -eq 1 ]]; then
        echo "[DEBUG] $*" >&2
    fi
}

# Get chat list
debug "Fetching chat list..."
CHATS=$(imsg chats --limit 50 --json 2>/dev/null || echo '[]')

if [[ "$CHATS" == "[]" ]] || [[ -z "$CHATS" ]]; then
    debug "No chats found (permissions issue or no messages)"
    exit 1
fi

# Extract chat IDs
CHAT_IDS=$(echo "$CHATS" | jq -r '.[].chatId // empty' 2>/dev/null || echo "")

if [[ -z "$CHAT_IDS" ]]; then
    debug "Could not extract chat IDs"
    exit 1
fi

debug "Found $(echo "$CHAT_IDS" | wc -l | tr -d ' ') chats"

# 2FA code patterns (ordered by specificity)
# Pattern 1: "Your code is 123456" / "verification code: 123456"
# Pattern 2: "G-123456" (Google style)
# Pattern 3: Standalone 6-8 digit codes
# Note: We match liberally, then extract digits only
PATTERNS=(
    'code.*[0-9]{6,8}'
    'verification.*[0-9]{6,8}'
    'G-[0-9]{6}'
    '[0-9]{6,8}'
)

# Search through messages in all chats
FOUND_CODE=""

for CHAT_ID in $CHAT_IDS; do
    debug "Checking chat ID: $CHAT_ID"
    
    # Fetch recent messages from this chat
    MESSAGES=$(imsg history --chat-id "$CHAT_ID" --limit "$LIMIT" --json 2>/dev/null || echo '[]')
    
    if [[ "$MESSAGES" == "[]" ]] || [[ -z "$MESSAGES" ]]; then
        continue
    fi
    
    # Process each message
    echo "$MESSAGES" | jq -c '.[]' 2>/dev/null | while read -r msg; do
        TEXT=$(echo "$msg" | jq -r '.text // empty' 2>/dev/null)
        SENDER_HANDLE=$(echo "$msg" | jq -r '.sender // empty' 2>/dev/null)
        DATE=$(echo "$msg" | jq -r '.date // empty' 2>/dev/null)
        
        # Skip if no text
        [[ -z "$TEXT" ]] && continue
        
        # Filter by sender if specified
        if [[ -n "$SENDER" ]] && [[ "$SENDER_HANDLE" != *"$SENDER"* ]]; then
            continue
        fi
        
        # Filter by age if specified
        if [[ -n "$MAX_AGE_MINUTES" ]] && [[ -n "$DATE" ]]; then
            MSG_TIMESTAMP=$(date -j -f "%Y-%m-%d %H:%M:%S" "$DATE" "+%s" 2>/dev/null || echo "0")
            NOW=$(date +%s)
            AGE_SECONDS=$((NOW - MSG_TIMESTAMP))
            MAX_AGE_SECONDS=$((MAX_AGE_MINUTES * 60))
            
            if [[ $AGE_SECONDS -gt $MAX_AGE_SECONDS ]]; then
                continue
            fi
        fi
        
        debug "Checking message: $TEXT"
        
        # Try each pattern
        for pattern in "${PATTERNS[@]}"; do
            if CODE=$(echo "$TEXT" | grep -iEo "$pattern" | grep -Eo '[0-9]{6,8}' | head -1); then
                if [[ -n "$CODE" ]]; then
                    debug "Found code: $CODE (pattern: $pattern)"
                    echo "$CODE"
                    exit 0
                fi
            fi
        done
    done
    
    # Check if we found a code in the while loop subshell
    if [[ $? -eq 0 ]]; then
        exit 0
    fi
done

debug "No 2FA code found in recent messages"
exit 1
