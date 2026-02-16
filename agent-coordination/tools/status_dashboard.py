#!/usr/bin/env python3
"""
Macklemore's Unified Status Dashboard (CLI)
Aggregates health checks across:
- Trading (Schwab Token)
- JiraFlow (Status URL)
- Heartbeat (Last checks)
- Tasks (Backlog count)
- Agent Coordination (Latest Checkpoint)
"""

import json
import os
import sys
import sqlite3
import time
from datetime import datetime, timedelta

# ANSI Colors
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"
RESET = "\033[0m"
BOLD = "\033[1m"

def get_relative_time(timestamp):
    if not timestamp:
        return "Never"
    try:
        if isinstance(timestamp, str): # ISO format
             dt = datetime.fromisoformat(timestamp)
             timestamp = dt.timestamp()
        
        dt = datetime.fromtimestamp(timestamp)
        now = datetime.now()
        delta = now - dt
        seconds = delta.total_seconds()
        
        if seconds < 60:
            return "Just now"
        elif seconds < 3600:
            return f"{int(seconds // 60)}m ago"
        elif seconds < 86400:
            return f"{int(seconds // 3600)}h ago"
        else:
            return f"{int(delta.days)}d ago"
    except Exception:
        return "Unknown"

def check_schwab_token():
    token_path = os.path.expanduser("~/openclaw-shared/workspace/trading/schwab_token.json")
    if not os.path.exists(token_path):
        return f"{RED}MISSING{RESET}"
    
    try:
        with open(token_path, 'r') as f:
            data = json.load(f)
            
            # Check created_at (timestamp) or issued_at (ISO)
            created_at = data.get("created_at", 0)
            issued_at_str = data.get("issued_at")
            
            if issued_at_str:
                try:
                    dt = datetime.fromisoformat(issued_at_str)
                    created_at = dt.timestamp()
                except ValueError:
                    pass
            
            expires_in = data.get("expires_in", 1800) # Default 30m
            age = time.time() - created_at
            
            status_color = GREEN if age < expires_in else RED
            status_text = "VALID" if age < expires_in else "EXPIRED"
            age_str = get_relative_time(created_at)
            
            return f"{status_color}{status_text}{RESET} (Created: {age_str})"
    except Exception as e:
        return f"{RED}ERROR{RESET} ({str(e)})"

def check_heartbeat_state():
    state_path = os.path.expanduser("~/openclaw-shared/workspace/memory/heartbeat-state.json")
    if not os.path.exists(state_path):
        return f"{YELLOW}NO STATE FILE{RESET}"
    
    try:
        with open(state_path, 'r') as f:
            data = json.load(f)
            checks = data.get("lastChecks", {})
            email_check = get_relative_time(checks.get("email"))
            calendar_check = get_relative_time(checks.get("calendar"))
            return f"Email: {email_check}, Calendar: {calendar_check}"
    except Exception:
        return f"{RED}CORRUPT{RESET}"

def check_tasks_db():
    db_path = os.path.expanduser("~/openclaw-shared/workspace/self_improvement/tasks.db")
    if not os.path.exists(db_path):
        return f"{YELLOW}NO DB{RESET}"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM tasks WHERE status IN ('new', 'pending', 'in_progress')")
        pending_count = cursor.fetchone()[0]
        conn.close()
        
        color = GREEN if pending_count < 5 else YELLOW if pending_count < 10 else RED
        return f"{color}{pending_count} Pending Tasks{RESET}"
    except Exception as e:
        return f"{RED}DB ERROR{RESET} ({str(e)})"

def check_agent_status():
    # Check multiple locations
    paths = [
        "/Volumes/EDrive-1/Projects/agent-coordination/STATUS.md",
        "/Volumes/EDrive/Projects/agent-coordination/STATUS.md",
        os.path.expanduser("~/EDrive-mount/Projects/agent-coordination/STATUS.md"),
        os.path.expanduser("~/openclaw-shared/workspace/agent-coordination/STATUS.md")
    ]
    
    status_path = None
    for p in paths:
        if os.path.exists(p):
            status_path = p
            break
            
    if not status_path:
        return f"{YELLOW}NO STATUS FILE FOUND{RESET}"
    
    try:
        with open(status_path, 'r') as f:
            lines = f.readlines()
            # Find last non-empty line
            last_line = ""
            for line in reversed(lines):
                if line.strip():
                    last_line = line.strip()
                    break
            
            # Truncate if too long
            display_text = last_line[:60] + ('...' if len(last_line) > 60 else '')
            path_display = f"({os.path.basename(os.path.dirname(status_path))})"
            return f"{CYAN}{display_text}{RESET} {path_display}"
    except Exception:
        return f"{RED}READ ERROR{RESET}"

def main():
    print(f"\n{BOLD}🎤 Macklemore's Unified Status Dashboard{RESET}")
    print(f"{BOLD}{'='*40}{RESET}")
    
    print(f"{BOLD}Trading (Schwab):{RESET}   {check_schwab_token()}")
    print(f"{BOLD}Heartbeat Checks:{RESET}   {check_heartbeat_state()}")
    print(f"{BOLD}Self-Improvement:{RESET}   {check_tasks_db()}")
    print(f"{BOLD}Latest Coordination:{RESET} {check_agent_status()}")
    
    print(f"{BOLD}{'='*40}{RESET}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

if __name__ == "__main__":
    main()
