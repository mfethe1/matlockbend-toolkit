# Browser Relay MVP - iMessage 2FA Extractor Setup

**Status:** Initial Prototype  
**Date:** 2026-02-15  
**Agent:** Macklemore (Agent B)

## Overview

This is the first piece of browser authentication automation: an iMessage 2FA code extractor that agents can call to automatically retrieve verification codes sent via SMS/iMessage, eliminating the need for human intervention during OAuth flows.

## Components

### 1. 2FA Code Extractor (`extract_2fa_code.sh`)
**Location:** `/Users/mfethe/openclaw-shared/workspace/scripts/extract_2fa_code.sh`

**Purpose:** Reads recent iMessages/SMS and extracts verification codes using pattern matching.

**Features:**
- Searches last N messages (default: 20, configurable via `--limit`)
- Supports multiple 2FA code patterns:
  - "Your code is 123456"
  - "Verification code: 123456"
  - "G-123456" (Google style)
  - Standalone 6-8 digit codes
- Filter by sender: `--sender "+14155551212"`
- Filter by age: `--max-age 5` (only codes from last 5 minutes)
- Debug mode: `--verbose`

**Usage:**
```bash
# Basic extraction (most recent code)
./scripts/extract_2fa_code.sh

# Filter by sender and time
./scripts/extract_2fa_code.sh --sender "+14155551212" --max-age 5

# Verbose mode for debugging
./scripts/extract_2fa_code.sh --verbose

# Check more messages
./scripts/extract_2fa_code.sh --limit 50
```

**Output:**
- On success: Prints the 6-8 digit code to stdout
- On failure: Exits with code 1 (no code found)

**Requirements:**
- macOS Messages.app signed in
- Full Disk Access for Terminal (see Setup below)
- `imsg` CLI installed (via `brew install steipete/tap/imsg`)

---

### 2. Chrome CDP Launcher (`chrome_cdp_launch.sh`)
**Location:** `/Users/mfethe/openclaw-shared/workspace/scripts/chrome_cdp_launch.sh`

**Purpose:** Launch Chrome with Chrome DevTools Protocol (CDP) remote debugging enabled for agent automation.

**Features:**
- Checks if Chrome CDP is already running
- Launches Chrome with dedicated user data directory (`~/.chrome-agent`)
- Enables remote debugging on port 9222
- Persists cookies/sessions between runs
- Waits for CDP to be ready before exiting

**Usage:**
```bash
# Launch Chrome with CDP
./scripts/chrome_cdp_launch.sh

# Output: http://localhost:9222
```

**What it does:**
1. Checks if CDP port 9222 is already in use
2. If Chrome is running without CDP, warns you to restart
3. If not running, launches Chrome with:
   - `--remote-debugging-port=9222`
   - `--user-data-dir=$HOME/.chrome-agent`
   - `--no-first-run`
   - `--no-default-browser-check`
4. Waits for CDP to be available (max 15 seconds)
5. Outputs CDP endpoint URL

**CDP Endpoint:** `http://localhost:9222`

**Test CDP Connection:**
```bash
curl http://localhost:9222/json/version
```

---

### 3. Persistent Chrome Service (`com.protelynx.chrome-agent.plist`)
**Location:** `/Users/mfethe/openclaw-shared/workspace/scripts/com.protelynx.chrome-agent.plist`

**Purpose:** macOS launchd service to keep Chrome running 24/7 with CDP enabled.

**Features:**
- Auto-starts Chrome at login
- Restarts Chrome if it crashes
- Dedicated user data directory for agent sessions
- Logs stdout/stderr to workspace

**Installation:**
```bash
# Copy plist to LaunchAgents
cp scripts/com.protelynx.chrome-agent.plist ~/Library/LaunchAgents/

# Load the service
launchctl load ~/Library/LaunchAgents/com.protelynx.chrome-agent.plist

# Check status
launchctl list | grep chrome-agent

# View logs
tail -f logs/chrome-agent-stdout.log
tail -f logs/chrome-agent-stderr.log
```

**Uninstall:**
```bash
# Unload service
launchctl unload ~/Library/LaunchAgents/com.protelynx.chrome-agent.plist

# Remove plist
rm ~/Library/LaunchAgents/com.protelynx.chrome-agent.plist
```

**Logs:**
- stdout: `/Users/mfethe/openclaw-shared/workspace/logs/chrome-agent-stdout.log`
- stderr: `/Users/mfethe/openclaw-shared/workspace/logs/chrome-agent-stderr.log`

---

## Setup Instructions

### Prerequisites

1. **Install imsg CLI:**
   ```bash
   brew install steipete/tap/imsg
   ```

2. **Grant Full Disk Access to Terminal:**
   - Open System Settings → Privacy & Security → Full Disk Access
   - Click the lock to make changes
   - Click `+` and add your terminal app:
     - `/Applications/Utilities/Terminal.app` (if using Terminal)
     - `/Applications/iTerm.app` (if using iTerm)
     - Or your terminal of choice
   - Restart your terminal

3. **Sign in to Messages.app:**
   - Ensure Messages.app is signed in with your iCloud account
   - Verify you can receive SMS/iMessage on this Mac

4. **Install Google Chrome:**
   - Download from https://www.google.com/chrome/
   - Or: `brew install --cask google-chrome`

### Verification Tests

#### Test 1: iMessage Access
```bash
# List recent chats
imsg chats --limit 5 --json

# If you see "authorization denied", Full Disk Access is not granted
```

#### Test 2: 2FA Extractor (Manual Test)
```bash
# Send yourself a test message with a code
# Then run:
./scripts/extract_2fa_code.sh --verbose

# Expected: Should extract the code or report "No 2FA code found"
```

#### Test 3: Chrome CDP Launch
```bash
# Launch Chrome with CDP
./scripts/chrome_cdp_launch.sh

# Expected output: http://localhost:9222

# Test CDP endpoint
curl http://localhost:9222/json/version

# Expected: JSON response with Chrome version info
```

#### Test 4: 2FA Code Patterns (No iMessage needed)
```bash
# Test regex patterns against sample strings
echo "Your verification code is 123456" | grep -Eo '[0-9]{6,8}' | head -1
# Expected: 123456

echo "G-987654" | grep -Eo '[0-9]{6,8}' | head -1
# Expected: 987654

echo "Code: 555444" | grep -Eo '[0-9]{6,8}' | head -1
# Expected: 555444
```

---

## Integration with OAuth Flows

### How it works:

1. **Agent initiates OAuth flow** (e.g., Google, Microsoft, GitHub)
2. **Service sends 2FA code via SMS** to your phone
3. **iMessage receives the code** on your Mac (via iCloud SMS relay)
4. **Agent calls `extract_2fa_code.sh`** to retrieve the code
5. **Agent submits code** to complete authentication
6. **Session persists** in Chrome user data directory

### Example Agent Workflow:

```bash
# 1. Start OAuth flow using CDP
# (agent navigates to OAuth provider)

# 2. Wait for 2FA prompt
# (agent detects "Enter verification code" form)

# 3. Extract code from iMessage
CODE=$(./scripts/extract_2fa_code.sh --max-age 2 --sender "Google")

# 4. If code found, submit it
if [[ -n "$CODE" ]]; then
    # Agent fills in code via CDP and submits
    echo "Code: $CODE"
else
    # Fallback: notify human
    echo "No code found - human intervention needed"
fi
```

---

## Troubleshooting

### Issue: "authorization denied" when running imsg
**Solution:** Grant Full Disk Access to your terminal (see Setup Instructions)

### Issue: Chrome won't start with CDP
**Solution:** 
1. Close all Chrome windows
2. Kill Chrome process: `killall "Google Chrome"`
3. Run launcher again: `./scripts/chrome_cdp_launch.sh`

### Issue: Port 9222 already in use
**Solution:**
```bash
# Check what's using the port
lsof -i :9222

# If it's Chrome, you're good (script will detect it)
# If it's something else, change CDP_PORT in chrome_cdp_launch.sh
```

### Issue: No 2FA code found
**Debug steps:**
1. Run with verbose: `./scripts/extract_2fa_code.sh --verbose`
2. Check if message exists: `imsg chats --limit 5 --json`
3. Verify Full Disk Access is granted
4. Check message content matches expected patterns

### Issue: launchd service won't start
**Solution:**
```bash
# Check for errors
launchctl list | grep chrome-agent

# View error logs
tail -20 ~/Library/Logs/chrome-agent-stderr.log

# Common fix: Fix username in plist
# Edit com.protelynx.chrome-agent.plist and replace 'mfethe' with your username
```

---

## Security Considerations

### iMessage Access
- Full Disk Access allows reading ALL messages
- Scripts only read recent messages (configurable limit)
- No messages are stored or transmitted
- Consider using `--max-age` to limit exposure window

### Chrome User Data
- Dedicated profile: `~/.chrome-agent` (separate from personal Chrome)
- Sessions/cookies persist (good for automation, risk if compromised)
- Consider periodically clearing: `rm -rf ~/.chrome-agent/Default/Cookies*`

### CDP Security
- CDP port 9222 is LOCAL ONLY (not exposed to network)
- Any process on your Mac can access CDP (full Chrome control)
- Do not expose port 9222 to network/internet

---

## Next Steps

### Phase 2: Browser Automation Framework
- [ ] Build CDP wrapper for common auth flows (Google, Microsoft, GitHub)
- [ ] Implement cookie persistence and session management
- [ ] Add screenshot capture on auth failures
- [ ] Build retry logic for flaky auth flows

### Phase 3: Multi-Service Support
- [ ] Support TOTP (Google Authenticator, Authy)
- [ ] Support email-based verification codes
- [ ] Support push notifications (via AppleScript automation)

### Phase 4: Agent Integration
- [ ] Add 2FA extractor to OpenClaw skills
- [ ] Build agent prompts for OAuth flows
- [ ] Implement auth failure escalation (notify human)
- [ ] Add auth success/failure logging

---

## Files Created

```
workspace/
├── scripts/
│   ├── extract_2fa_code.sh          # 2FA code extractor (executable)
│   ├── chrome_cdp_launch.sh         # Chrome CDP launcher (executable)
│   └── com.protelynx.chrome-agent.plist  # launchd service definition
├── logs/
│   ├── chrome-agent-stdout.log      # Chrome service logs
│   └── chrome-agent-stderr.log
└── research/
    └── BROWSER_MVP_SETUP.md         # This file
```

---

## Resources

- **imsg CLI:** https://imsg.to
- **Chrome DevTools Protocol:** https://chromedevtools.github.io/devtools-protocol/
- **CDP Node.js library:** https://github.com/cyrus-and/chrome-remote-interface
- **launchd reference:** https://www.launchd.info/

---

**Built by:** Macklemore (Agent B - COO)  
**Date:** 2026-02-15 23:52 EST  
**Status:** ✅ Prototype Complete - Ready for Testing
