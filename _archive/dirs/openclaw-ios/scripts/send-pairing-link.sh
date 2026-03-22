#!/usr/bin/env bash
# send-pairing-link.sh — Generate an OpenClaw iOS pairing deep link and send it via Telegram.
#
# Usage:
#   ./send-pairing-link.sh                  # sends to default Telegram chat
#   ./send-pairing-link.sh --name "My iPhone"
#   CHAT_ID=-5100786543 ./send-pairing-link.sh
#
# Prerequisites:
#   - openclaw CLI installed and gateway running
#   - Gateway exposed via Tailscale (port 443, WSS)

set -euo pipefail

# --- Configuration ---
GATEWAY_HOST="${GATEWAY_HOST:-michaels-mac-mini.tailf243d5.ts.net}"
GATEWAY_PORT="${GATEWAY_PORT:-443}"
DEVICE_NAME="${DEVICE_NAME:-iPhone}"
CHAT_ID="${CHAT_ID:--5100786543}"

# Parse args
while [[ $# -gt 0 ]]; do
  case "$1" in
    --name) DEVICE_NAME="$2"; shift 2 ;;
    --chat) CHAT_ID="$2"; shift 2 ;;
    --host) GATEWAY_HOST="$2"; shift 2 ;;
    *) echo "Unknown option: $1"; exit 1 ;;
  esac
done

# --- Get gateway token ---
GATEWAY_TOKEN=$(openclaw config get gateway.auth.token --json 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin))" 2>/dev/null || echo "")

if [[ -z "$GATEWAY_TOKEN" ]]; then
  echo "ERROR: Could not read gateway.auth.token from openclaw config."
  echo "Set GATEWAY_TOKEN env var manually or check 'openclaw config get gateway.auth.token'"
  exit 1
fi

# --- Build deep link ---
WSS_URL="wss://${GATEWAY_HOST}:${GATEWAY_PORT}"
URL_ENCODED=$(python3 -c "import urllib.parse,sys; print(urllib.parse.quote(sys.argv[1]))" "$WSS_URL")
NAME_ENCODED=$(python3 -c "import urllib.parse,sys; print(urllib.parse.quote(sys.argv[1]))" "$DEVICE_NAME")
DEEP_LINK="openclaw://pair?url=${URL_ENCODED}&token=${GATEWAY_TOKEN}&name=${NAME_ENCODED}"

echo "Deep link: $DEEP_LINK"

# --- Send via openclaw message to Telegram ---
openclaw message send \
  --channel telegram \
  --target "$CHAT_ID" \
  --message "📱 **Tap to pair your iPhone with OpenClaw:**

[Pair Now](${DEEP_LINK})

_Or copy this link:_ \`${DEEP_LINK}\`" \
  2>&1

echo "✅ Pairing link sent to Telegram chat $CHAT_ID"
