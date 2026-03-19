import re
import sys
from collections import Counter
from datetime import datetime

def analyze(log_path="/Users/mfethe/.openclaw/logs/gateway.err.log"):
    errors = Counter()
    try:
        with open(log_path, 'r') as f:
            lines = f.readlines()
            for line in lines[-500:]:
                if "isError=true" in line:
                    match = re.search(r'error=(.*?)(?:$|\n)', line)
                    if match:
                        err = match.group(1).strip()
                        errors[err] += 1
        
        print("--- Gateway Recent Error Summary (Last 500 lines) ---")
        if not errors:
            print("No errors found.")
        for err, count in errors.most_common():
            print(f"{count}x: {err}")
    except Exception as e:
        print(f"Failed to read log: {e}")

if __name__ == "__main__":
    analyze()
