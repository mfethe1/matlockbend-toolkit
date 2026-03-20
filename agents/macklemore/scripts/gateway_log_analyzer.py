import re
import sys
from collections import Counter
from datetime import datetime

def analyze(log_path="/Users/mfethe/.openclaw/logs/gateway.err.log"):
    errors = Counter()
    try:
        with open(log_path, "r") as f:
            lines = f.readlines()
            for line in lines[-1000:]:
                if "isError=true" in line:
                    match = re.search(r"error=(.*?)(?:$|\n)", line)
                    if match:
                        err = "isError: " + match.group(1).strip()
                        errors[err] += 1
                elif "[ws] closed before connect" in line:
                    match = re.search(r"reason=(.*?)(?:$|\n)", line)
                    if match:
                        err = "WS Drop: " + match.group(1).strip()
                        errors[err] += 1
                elif "security audit:" in line:
                    match = re.search(r"reason=(.*?)\s", line)
                    if match:
                        err = "Security Audit: " + match.group(1).strip()
                        errors[err] += 1
        
        print("--- Gateway Recent Error Summary (Last 1000 lines) ---")
        if not errors:
            print("No errors found.")
        for err, count in errors.most_common():
            print(f"{count}x: {err}")
    except Exception as e:
        print(f"Failed to read log: {e}")

if __name__ == "__main__":
    analyze()
