#!/usr/bin/env python3
import urllib.request
import json
import sys

def check_endpoint(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                return True
            else:
                return False
    except Exception as e:
        print(f"Error connecting to {url}: {e}")
        return False

def run_healthcheck():
    endpoints = [
        "https://api-production-86f5.up.railway.app/ready"
    ]
    
    all_healthy = True
    for url in endpoints:
        print(f"Checking {url}...")
        if not check_endpoint(url):
            print(f"FAILED: {url}")
            all_healthy = False
        else:
            print(f"OK: {url}")
            
    if not all_healthy:
        sys.exit(1)
    else:
        print("All memU endpoints healthy.")
        sys.exit(0)

if __name__ == "__main__":
    run_healthcheck()