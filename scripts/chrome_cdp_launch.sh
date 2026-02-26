#!/bin/bash
# Chrome CDP Launcher - Start Chrome with remote debugging for agent automation

set -euo pipefail

# Configuration
CDP_PORT=9222
USER_DATA_DIR="$HOME/.chrome-agent"
CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $*"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $*"
}

# Check if Chrome is installed
if [[ ! -f "$CHROME_PATH" ]]; then
    log_error "Chrome not found at: $CHROME_PATH"
    log_info "Please install Google Chrome or update CHROME_PATH in this script"
    exit 1
fi

# Check if Chrome is already running with CDP
if lsof -i :$CDP_PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    PID=$(lsof -i :$CDP_PORT -sTCP:LISTEN -t)
    log_info "Chrome CDP already running on port $CDP_PORT (PID: $PID)"
    echo "http://localhost:$CDP_PORT"
    exit 0
fi

# Check if Chrome is running WITHOUT CDP (need to restart it)
if pgrep -f "Google Chrome" >/dev/null 2>&1; then
    log_warn "Chrome is running but CDP is not enabled on port $CDP_PORT"
    log_warn "You may need to close Chrome and restart it with remote debugging"
    log_warn "Or run: killall 'Google Chrome' && $0"
    exit 1
fi

# Create user data directory if it doesn't exist
if [[ ! -d "$USER_DATA_DIR" ]]; then
    log_info "Creating Chrome user data directory: $USER_DATA_DIR"
    mkdir -p "$USER_DATA_DIR"
fi

# Launch Chrome with CDP enabled
log_info "Launching Chrome with remote debugging on port $CDP_PORT"
log_info "User data directory: $USER_DATA_DIR"

# Launch Chrome in background
"$CHROME_PATH" \
    --remote-debugging-port=$CDP_PORT \
    --user-data-dir="$USER_DATA_DIR" \
    --no-first-run \
    --no-default-browser-check \
    >/dev/null 2>&1 &

CHROME_PID=$!

# Wait for Chrome to start and CDP to be available
log_info "Waiting for Chrome to start (PID: $CHROME_PID)..."
for i in {1..30}; do
    if curl -s "http://localhost:$CDP_PORT/json/version" >/dev/null 2>&1; then
        log_info "Chrome CDP is ready!"
        echo "http://localhost:$CDP_PORT"
        exit 0
    fi
    sleep 0.5
done

log_error "Chrome CDP did not become available within 15 seconds"
log_error "Check if Chrome started correctly (PID: $CHROME_PID)"
exit 1
