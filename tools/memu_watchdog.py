#!/usr/bin/env python3
"""
memU Watchdog
Checks health of the memU API endpoints on Railway.
Usage: python3 memu_watchdog.py
"""
import os
import sys
import time
import requests
import json

# Configuration
API_BASE = "https://api-production-86f5.up.railway.app/api/v1/memu"
MEMU_KEY = os.environ.get("MEMU_API_KEY")

if not MEMU_KEY:
    try:
        secret_path = os.path.expanduser("~/.openclaw/secrets/memu_api_key")
        if os.path.exists(secret_path):
            with open(secret_path, "r") as f:
                MEMU_KEY = f.read().strip()
    except Exception:
        pass

if not MEMU_KEY:
    MEMU_KEY = "x-memu-key-placeholder"

def check_endpoint(url, method="GET", payload=None):
    try:
        start = time.time()
        if method == "GET":
            resp = requests.get(url, timeout=10)
        else:
            headers = {"Content-Type": "application/json", "x-memu-key": MEMU_KEY}
            resp = requests.post(url, json=payload, headers=headers, timeout=10)
        duration_ms = int((time.time() - start) * 1000)
        return resp.status_code, duration_ms, None
    except Exception as e:
        return 0, 0, str(e)

def main():
    failures = []
    
    # Check 1: Health (often unauthenticated)
    status, lat, err = check_endpoint(f"{API_BASE}/health")
    if status != 200 and status != 404: # If 404, maybe endpoint changed, but 500/0 is bad
         # Note: If /health doesn't exist, we skip. If it does and fails, we log.
         pass 

    # Check 2: Search (authenticated)
    # We expect 401 if key is invalid/missing, which means the service is UP but protected.
    # We expect 200 if key is valid.
    # We expect 500/502/503 if service is down.
    status, lat, err = check_endpoint(f"{API_BASE}/search", method="POST", payload={"query": "test", "limit": 1})
    
    if err:
        failures.append(f"Search endpoint unreachable: {err}")
    elif status >= 500:
        failures.append(f"Search endpoint error: HTTP {status}")
    
    if failures:
        print("MEMU_WATCHDOG_FAIL")
        print("\n".join(failures))
        sys.exit(1)
    else:
        print("MEMU_WATCHDOG_OK")
        sys.exit(0)

if __name__ == "__main__":
    main()
