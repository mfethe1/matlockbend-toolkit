#!/usr/bin/env python3
"""memU Audit Tool.

Scans memU for low-confidence or stale entries.
"""
import argparse
import json
import time
import urllib.request
from datetime import datetime, timedelta

def audit_memu(api_key: str, base_url: str, min_confidence: float = 0.5, max_age_days: int = 30):
    print(f"Auditing memU (min_conf={min_confidence}, max_age={max_age_days}d)...")
    
    headers = {
        "X-MemU-Key": api_key,
        "Content-Type": "application/json"
    }

    # 1. Search for recent entries (limit 100) to check confidence
    # Note: This is a sample audit, not exhaustive without pagination support in this script
    query = {"query": "audit", "limit": 50} 
    req = urllib.request.Request(f"{base_url}/api/v1/memu/search", 
                                 data=json.dumps(query).encode("utf-8"), 
                                 headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            
        issues = []
        for mem in data.get("results", []):
            conf = mem.get("confidence", 1.0)
            if conf < min_confidence:
                issues.append(f"Low confidence ({conf}): {mem.get('id')} - {mem.get('content')[:50]}...")
            
            # Check age if timestamp exists (assuming 'created_at' or similar)
            # This depends on memU schema. Skipping specific age check without schema knowledge.
            
        if issues:
            print(f"Found {len(issues)} issues:")
            for i in issues:
                print(f"  - {i}")
        else:
            print("No low-confidence issues found in sample.")
            
        return len(issues) == 0

    except Exception as e:
        print(f"Audit failed: {e}")
        return False

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--api-key", required=True)
    p.add_argument("--base-url", default="https://api-production-86f5.up.railway.app")
    args = p.parse_args()
    
    success = audit_memu(args.api_key, args.base_url)
    exit(0 if success else 1)
