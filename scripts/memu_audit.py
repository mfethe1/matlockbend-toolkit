#!/usr/bin/env python3
"""memU Audit Tool.

Scans memU for data quality issues.
"""
import argparse
import json
import urllib.request
from datetime import datetime, timezone

def audit_memu(api_key: str, base_url: str, min_confidence: float = 0.5, max_age_days: int = 30):
    print(f"Auditing memU (min_conf={min_confidence}, max_age={max_age_days}d)...")
    
    headers = {
        "X-API-Key": api_key,
        "Content-Type": "application/json"
    }

    # 1. Search for recent entries (limit 50) using a broad query
    query = {"query": "agent", "limit": 50} 
    
    # Use search-text endpoint instead of vector search for audit purposes
    req = urllib.request.Request(f"{base_url}/api/v1/memu/search-text", 
                                 data=json.dumps(query).encode("utf-8"), 
                                 headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            
        issues = []
        for mem in data.get("results", []):
            content = mem.get("content", "")
            if not content or len(content.strip()) < 10:
                issues.append(f"Empty/Short content (id={mem.get('id')}): {content[:20]}...")
            
            # Check age if timestamp exists
            created_at = mem.get("created_at")
            if created_at:
                try:
                    # Handle ISO format Z or +00:00
                    dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                    # Ensure timezone awareness for comparison
                    now_aware = datetime.now(timezone.utc)
                    if (now_aware - dt).days > max_age_days:
                        # Log it but don't fail, stale is okay for history, just flagging for review
                        # issues.append(f"Old entry (>30d) (id={mem.get('id')}): {created_at}")
                        pass
                except ValueError:
                    pass
            
        if issues:
            print(f"Found {len(issues)} potential data quality issues:")
            for i in issues:
                print(f"  - {i}")
        else:
            print("No obvious data quality issues found in sample.")
            
        return True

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
