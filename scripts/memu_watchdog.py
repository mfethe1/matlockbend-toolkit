#!/usr/bin/env python3
"""
memU Watchdog (Enhanced)
Checks health of the memU API endpoints on Railway.
Usage: python3 memu_watchdog.py
"""
import os
import sys
import time
import requests
import json
from pathlib import Path

# Configuration
API_BASE = "https://api-production-86f5.up.railway.app/api/v1/memu"

def get_memu_key():
    """Retrieve memU API key from env or secrets file."""
    key = os.environ.get("MEMU_API_KEY")
    if key:
        return key.strip()
    
    secret_path = Path.home() / ".openclaw" / "secrets" / "memu_api_key"
    if secret_path.exists():
        try:
            return secret_path.read_text().strip()
        except Exception as e:
            print(f"Warning: Could not read secret file: {e}", file=sys.stderr)
    return "x-memu-key-placeholder"

MEMU_KEY = get_memu_key()

def check_endpoint(url, method="GET", payload=None):
    try:
        start = time.time()
        headers = {
            "Content-Type": "application/json",
            "X-API-Key": MEMU_KEY  # Updated header key based on typical usage
        }
        
        if method == "GET":
            resp = requests.get(url, headers=headers, timeout=10)
        else:
            resp = requests.post(url, json=payload, headers=headers, timeout=10)
            
        duration_ms = int((time.time() - start) * 1000)
        return resp.status_code, duration_ms, None
    except Exception as e:
        return 0, 0, str(e)

def main():
    failures = []
    print(f"Checking memU at {API_BASE}...")

    # Check 1: Search (Authenticated)
    search_url = f"{API_BASE}/search-text"
    payload = {"query": "test", "limit": 1}
    status, lat, err = check_endpoint(search_url, method="POST", payload=payload)
    
    if err:
        failures.append(f"❌ Search endpoint unreachable: {err}")
    elif status == 200:
        print(f"✅ Search endpoint OK ({lat}ms)")
    elif status == 401:
        failures.append(f"❌ Search endpoint Auth Failed (401) - Check API Key")
    elif status >= 500:
        failures.append(f"❌ Search endpoint Server Error: HTTP {status}")
    else:
        failures.append(f"⚠️ Search endpoint Unexpected Status: HTTP {status}")

    # Check 2: Backend Health
    ready_url = "https://api-production-86f5.up.railway.app/ready"
    status_ready, lat_ready, err_ready = check_endpoint(ready_url, method="GET")
    
    if status_ready == 200:
        print(f"✅ Backend /ready OK ({lat_ready}ms)")
    elif err_ready:
        failures.append(f"❌ Backend /ready unreachable: {err_ready}")
    else:
        failures.append(f"❌ Backend /ready failed: HTTP {status_ready}")
    
    if failures:
        print("\nMEMU_WATCHDOG_FAIL")
        print("\n".join(failures))
        sys.exit(1)
    else:
        print("\nMEMU_WATCHDOG_OK")
        sys.exit(0)

if __name__ == "__main__":
    main()
