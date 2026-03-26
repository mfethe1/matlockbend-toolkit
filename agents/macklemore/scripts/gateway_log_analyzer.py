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

def parse_time(ts_str):
    try:
        ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return ts
    except Exception:
        return datetime.min.replace(tzinfo=timezone.utc)

def count_recent(ts_list, now):
    count = 0
    for ts_str in ts_list:
        ts = parse_time(ts_str)
        if now - ts < timedelta(minutes=15):
            count += 1
    return count

def analyze(log_path="/Users/mfethe/.openclaw/logs/gateway.err.log", json_output=False):
    errors = Counter()
    last_seen = {}
    
    # Model specific error tracking
    anthropic_overloads = []
    anthropic_500s = []
    anthropic_rate_limits = []
    google_timeouts = []
    cascading_failovers = []
    gateway_crashes = []
    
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
                    elif "rate limit" in line.lower() or "429" in line:
                        anthropic_rate_limits.append(ts_str)
                
                # Check for Google timeouts
                if "FailoverError: LLM request timed out" in line and ("provider=google" in line or "gemini" in line):
                    google_timeouts.append(ts_str)
                
                # Check for failover cascades
                if "model fallback decision: decision=candidate_failed" in line:
                    cascading_failovers.append(ts_str)

                # Check for Gateway WS connection death
                if "Max reconnect attempts" in line and "reached after code 1005" in line:
                    gateway_crashes.append(ts_str)
                elif "Uncaught exception" in line:
                    gateway_crashes.append(ts_str)
                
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
        
        now = datetime.now(timezone.utc)
        recent_overloads = count_recent(anthropic_overloads, now)
        recent_500s = count_recent(anthropic_500s, now)
        recent_rate_limits = count_recent(anthropic_rate_limits, now)
        recent_google_timeouts = count_recent(google_timeouts, now)
        recent_failovers = count_recent(cascading_failovers, now)
        recent_crashes = count_recent(gateway_crashes, now)
        
        needs_switch = recent_overloads > 2 or recent_500s > 2 or recent_google_timeouts > 2 or recent_rate_limits > 5
        needs_restart = recent_crashes > 0
                
        if json_output:
            out = {
                "errors": [{"error": k, "count": v, "last_seen": last_seen.get(k, "unknown")} for k, v in errors.most_common(15)],
                "anthropic_overloads_last_15m": recent_overloads,
                "anthropic_500s_last_15m": recent_500s,
                "anthropic_429s_last_15m": recent_rate_limits,
                "google_timeouts_last_15m": recent_google_timeouts,
                "cascading_failovers_last_15m": recent_failovers,
                "gateway_crashes_last_15m": recent_crashes,
                "recommendation": "RESTART_GATEWAY" if needs_restart else ("SWITCH_MODEL" if needs_switch else "OK")
            }
            print(json.dumps(out, indent=2))
        else:
            print("--- Gateway Recent Error Summary (Last 5000 lines) ---")
            if not errors:
                print("No errors found.")
            for err, count in errors.most_common(15):
                print(f"{count:4d}x: {err[:80]:<80} | Last: {last_seen.get(err, 'unknown')}")
            
            print("\n--- System Health ---")
            print(f"Anthropic Overload (529) in last 15m: {recent_overloads}")
            print(f"Anthropic Server Error (500) in last 15m: {recent_500s}")
            print(f"Anthropic Rate Limits (429) in last 15m: {recent_rate_limits}")
            print(f"Google Timeout in last 15m: {recent_google_timeouts}")
            print(f"Cascading Failovers in last 15m: {recent_failovers}")
            print(f"Gateway Crashes/WS Drops in last 15m: {recent_crashes}")
            
            if needs_restart:
                print("🚨 CRITICAL: Gateway crashed or disconnected recently. Consider 'openclaw gateway restart'.")
            elif needs_switch:
                print("⚠️ ACTION: API is struggling (Timeouts/500s/429s)! Switch default model to an alternative openrouter model or local Nemotron.")
            else:
                print("✅ System health nominal.")
                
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
