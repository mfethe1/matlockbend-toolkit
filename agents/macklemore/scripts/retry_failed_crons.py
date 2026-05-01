#!/usr/bin/env python3
import json
import subprocess
import re
import sys

def main():
    try:
        # We use the openclaw gateway tool or we can use the clawdbot cli if available, 
        # but the easiest way is via the default_api:cron tool or just `openclaw cron list` if it exists.
        # Wait, the CLI is just openclaw
        result = subprocess.run(["openclaw", "cron", "list", "--json"], capture_output=True, text=True)
        if result.returncode != 0:
            print("Failed to list crons")
            sys.exit(0)
            
        data = json.loads(result.stdout)
        jobs = data.get("jobs", [])
        
        network_patterns = [
            r"Network request.*failed",
            r"Connection error",
            r"ECONNREFUSED",
            r"ETIMEDOUT",
            r"ENOTFOUND",
            r"sendMessage.*failed",
            r"Message failed",
            r"fetch failed",
            r"socket hang up",
            r"timeout",
            r"FailoverError.*timed out"
        ]
        
        recovered = 0
        for job in jobs:
            if not job.get("enabled", True):
                continue
            
            state = job.get("state", {})
            if state.get("lastStatus") == "error":
                err = state.get("lastError", "")
                
                is_network = False
                for p in network_patterns:
                    if re.search(p, err, re.IGNORECASE):
                        is_network = True
                        break
                        
                if is_network:
                    job_id = job.get("id")
                    name = job.get("name", job_id)
                    print(f"Retrying failed cron: {name} (Error: {err})")
                    subprocess.run(["openclaw", "cron", "run", job_id])
                    recovered += 1
                    
        if recovered == 0:
            print("No failed network crons to recover.")
        else:
            print(f"Recovered {recovered} jobs.")
            
    except Exception as e:
        print(f"Error checking crons: {e}")

if __name__ == "__main__":
    main()
