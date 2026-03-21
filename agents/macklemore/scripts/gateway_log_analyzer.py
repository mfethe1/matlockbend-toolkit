import re
import sys
from collections import Counter
from datetime import datetime
import json

def extract_timestamp(line):
    # Try parsing json
    try:
        data = json.loads(line)
        if "time" in data:
            return data["time"]
    except:
        pass
    
    # Try searching for ISO timestamps
    match = re.search(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+(?:Z|[-+]\d{2}:\d{2}))', line)
    if match:
        return match.group(1)
    return "unknown"

def analyze(log_path="/Users/mfethe/.openclaw/logs/gateway.err.log"):
    errors = Counter()
    last_seen = {}
    try:
        with open(log_path, "r") as f:
            lines = f.readlines()
            for line in lines[-2000:]:
                ts = extract_timestamp(line)
                
                if "isError=true" in line:
                    match = re.search(r"error=(.*?)(?:$|\n)", line)
                    if match:
                        err = "isError: " + match.group(1).strip()
                        errors[err] += 1
                        last_seen[err] = ts
                elif "[ws] closed before connect" in line:
                    match = re.search(r"reason=(.*?)(?:$|\n)", line)
                    if match:
                        err = "WS Drop: " + match.group(1).strip()
                        errors[err] += 1
                        last_seen[err] = ts
                elif "security audit:" in line:
                    match = re.search(r"reason=(.*?)\s", line)
                    if match:
                        err = "Security Audit: " + match.group(1).strip()
                        errors[err] += 1
                        last_seen[err] = ts
                elif "Unhandled Promise Rejection" in line or "Exception" in line:
                    err = "Unhandled Exception"
                    errors[err] += 1
                    last_seen[err] = ts
        
        print("--- Gateway Recent Error Summary (Last 2000 lines) ---")
        if not errors:
            print("No errors found.")
        for err, count in errors.most_common(15):
            print(f"{count:4d}x: {err[:80]:<80} | Last: {last_seen.get(err, 'unknown')}")
    except Exception as e:
        print(f"Failed to read log: {e}")

if __name__ == "__main__":
    analyze()
