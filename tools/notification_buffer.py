#!/usr/bin/env python3
"""
Notification buffer for P1/P2 alert batching.
Agents append to this file; digest crons flush and clear it.

Usage:
  python3 notification_buffer.py append --priority P1 --message "JiraFlow health check failed"
  python3 notification_buffer.py flush --priority P1
  python3 notification_buffer.py flush --priority P2
"""
import json, os, sys, argparse
from datetime import datetime, timezone

BUFFER_FILE = os.path.expanduser("~/.openclaw/notification_buffer.jsonl")

def append_message(priority: str, message: str, source: str = "agent"):
    os.makedirs(os.path.dirname(BUFFER_FILE), exist_ok=True)
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "priority": priority.upper(),
        "source": source,
        "message": message
    }
    with open(BUFFER_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"BUFFERED [{priority}]: {message}")

def flush_messages(priority: str = None):
    if not os.path.exists(BUFFER_FILE):
        print("BUFFER_EMPTY")
        return []
    
    with open(BUFFER_FILE, "r") as f:
        lines = f.readlines()
    
    entries = []
    remaining = []
    for line in lines:
        try:
            e = json.loads(line.strip())
            if priority is None or e.get("priority") == priority.upper():
                entries.append(e)
            else:
                remaining.append(line)
        except:
            remaining.append(line)
    
    # Write back remaining
    with open(BUFFER_FILE, "w") as f:
        f.writelines(remaining)
    
    if not entries:
        print("BUFFER_EMPTY")
        return []
    
    print(f"FLUSHED {len(entries)} entries")
    for e in entries:
        print(f"  [{e['priority']}] {e['ts'][:19]} {e['source']}: {e['message']}")
    return entries

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["append", "flush", "list"])
    parser.add_argument("--priority", default="P1")
    parser.add_argument("--message", default="")
    parser.add_argument("--source", default="agent")
    args = parser.parse_args()
    
    if args.action == "append":
        append_message(args.priority, args.message, args.source)
    elif args.action == "flush":
        flush_messages(args.priority if args.priority != "ALL" else None)
    elif args.action == "list":
        flush_messages(None)
        # Re-read to not actually flush
        if os.path.exists(BUFFER_FILE):
            with open(BUFFER_FILE, "r") as f:
                print(f.read())
