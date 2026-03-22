#!/usr/bin/env python3
import re
import sys
import json
from collections import Counter
from datetime import datetime, timezone, timedelta

def extract_timestamp(line):
    # Try searching for ISO timestamps
    match = re.search(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[-+]\d{2}:\d{2}))', line)
    if match:
        return match.group(1)
    return "unknown"

def analyze(log_path="/Users/mfethe/.openclaw/logs/gateway.err.log", json_output=False):
    errors = Counter()
    last_seen = {}
    anthropic_overloads = []
    anthropic_500s = []
    
    try:
        with open(log_path, "r") as f:
            lines = f.readlines()
            # Analyze last 5000 lines for a wider window
            for line in lines[-5000:]:
                ts_str = extract_timestamp(line)
                
                # Check for Anthropic overload or 500 specifically
                if "provider=anthropic" in line:
                    if "temporarily overloaded" in line or "529" in line:
                        anthropic_overloads.append(ts_str)
                    elif "Internal server error" in line or "500" in line:
                        anthropic_500s.append(ts_str)
                
                if "isError=true" in line:
                    match = re.search(r"error=(.*?)(?:$|\n)", line)
                    if match:
                        err = "isError: " + match.group(1).strip()
                        errors[err] += 1
                        last_seen[err] = ts_str
                elif "[ws] closed before connect" in line:
                    match = re.search(r"reason=(.*?)(?:$|\n)", line)
                    if match:
                        err = "WS Drop: " + match.group(1).strip()
                        errors[err] += 1
                        last_seen[err] = ts_str
                elif "security audit:" in line:
                    match = re.search(r"reason=(.*?)\s", line)
                    if match:
                        err = "Security Audit: " + match.group(1).strip()
                        errors[err] += 1
                        last_seen[err] = ts_str
                elif "Unhandled Promise Rejection" in line or "Exception" in line:
                    err = "Unhandled Exception"
                    errors[err] += 1
                    last_seen[err] = ts_str
        
        # Analyze errors in last 15 minutes
        recent_overloads = 0
        recent_500s = 0
        now = datetime.now(timezone.utc)
        
        def count_recent(ts_list):
            count = 0
            for ts_str in ts_list:
                try:
                    ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    # If timezone is missing, assume local but since we want robust, try to handle naive
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=timezone.utc)
                    
                    if now - ts < timedelta(minutes=15):
                        count += 1
                except Exception:
                    pass
            return count
            
        recent_overloads = count_recent(anthropic_overloads)
        recent_500s = count_recent(anthropic_500s)
                
        if json_output:
            out = {
                "errors": [{"error": k, "count": v, "last_seen": last_seen.get(k, "unknown")} for k, v in errors.most_common(15)],
                "anthropic_overloads_last_15m": recent_overloads,
                "anthropic_500s_last_15m": recent_500s,
                "recommendation": "SWITCH_MODEL" if (recent_overloads > 2 or recent_500s > 2) else "OK"
            }
            print(json.dumps(out, indent=2))
        else:
            print("--- Gateway Recent Error Summary (Last 5000 lines) ---")
            if not errors:
                print("No errors found.")
            for err, count in errors.most_common(15):
                print(f"{count:4d}x: {err[:80]:<80} | Last: {last_seen.get(err, 'unknown')}")
            
            print("\n--- Model Health ---")
            print(f"Anthropic Overload (529) in last 15m: {recent_overloads}")
            print(f"Anthropic Server Error (500) in last 15m: {recent_500s}")
            if recent_overloads > 2 or recent_500s > 2:
                print("⚠️ ACTION: Anthropic API is struggling! Switch default model to openrouter/moonshotai/kimi-k2.5 or openai-codex/gpt-5.4!")
            else:
                print("✅ Model health nominal.")
                
    except Exception as e:
        if json_output:
            print(json.dumps({"error": str(e)}))
        else:
            print(f"Failed to read log: {e}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()
    analyze(json_output=args.json)
