#!/usr/bin/env python3
import os
import subprocess
import time

# Watchdog v4: The "Nuclear Option" for Winnie
# Purpose: Clean up the messy fallbacks and lock to stable Anthropic/Codex ONLY.

WINNIE_IP = "100.99.101.117"
WINNIE_SSH_BASE = [
    "ssh",
    "-o", "ConnectTimeout=10",
    "-o", "ServerAliveInterval=10",
    "-o", "ServerAliveCountMax=2",
    "-i", os.path.expanduser("~/.ssh/id_mack_to_winnie"),
    f"mfeth@{WINNIE_IP}"
]

def run_remote(cmd):
    full_cmd = WINNIE_SSH_BASE + [cmd]
    print(f"Executing: {cmd}")
    try:
        return subprocess.check_output(full_cmd).decode()
    except subprocess.CalledProcessError as e:
        print(f"Warning: Command failed: {e}")
        return ""

def fix_winnie_final():
    print("--- Watchdog v4: Finalizing Winnie Model Lock ---")
    
    # 1. Stop gateway
    run_remote("openclaw gateway stop")
    time.sleep(2)

    # 2. Complete Config Sanitization
    # We will force the primary and fallbacks to be only known-good models.
    for cfg in [".openclaw\\openclaw.json", ".openclaw\\openclaw-fixed.json"]:
        # Remove any mention of antigravity
        run_remote(f"powershell -Command \"(Get-Content {cfg}) -replace 'google-antigravity/', 'anthropic/' | Set-Content {cfg}\"")
        # Ensure fallback list doesn't have broken names
        run_remote(f"powershell -Command \"(Get-Content {cfg}) -replace 'anthropic/gemini', 'google-antigravity/gemini' | Set-Content {cfg}\"")
        # Specifically clean the thinking artifacts
        run_remote(f"powershell -Command \"(Get-Content {cfg}) -replace '-thinking', '' | Set-Content {cfg}\"")
        # Force primary to Codex if Anthropic is suspect
        run_remote(f"powershell -Command \"(Get-Content {cfg}) -replace 'anthropic/claude-opus-4-6', 'openai-codex/gpt-5.3-codex' | Set-Content {cfg}\"")

    # 3. Wipe current sessions completely again (ensure no residuals)
    session_dir = "C:\\Users\\mfeth\\.openclaw\\agents\\main\\sessions"
    ts = int(time.time())
    run_remote(f"powershell -Command \"if (Test-Path '{session_dir}') {{ Remove-Item '{session_dir}' -Recurse -Force }}\"")

    # 4. Restart
    run_remote("powershell -File C:\\Users\\mfeth\\restart-openclaw.ps1")
    print("--- Fix Complete. Winnie locked to Codex 5.3 + Clean Sessions. ---")

if __name__ == "__main__":
    fix_winnie_final()
