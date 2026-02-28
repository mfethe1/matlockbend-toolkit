#!/usr/bin/env python3
"""
memU Stale Memory TTL Enforcer (Client-Side)
Based on docs/memu_improvements/2026-02-28_memory-staleness-ttl-spec.md

Usage:
  python3 tools/memu_ttl_enforcer.py --dry-run
  python3 tools/memu_ttl_enforcer.py --execute

Logic:
1. Fetches recent memories (limit=2000) via /recent endpoint.
2. Identifies stale entries:
   - Older than 90 days (default)
   - Access count < 3 (low utility)
   - Not marked 'permanent' in metadata
3. Archives them:
   - Appends '[ARCHIVED]' to content (since we lack metadata update endpoint)
   - Or deletes them if policy allows (default: archive)
"""

import argparse
import datetime
import json
import os
import sys
import time
from typing import Any, Dict, List

import httpx

# Configuration
MEMU_BASE_URL = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app").rstrip("/")
MEMU_API_KEY = os.getenv("MEMU_API_KEY")
STALE_DAYS = 90
MIN_ACCESS_COUNT = 3


def get_api_key() -> str:
    if MEMU_API_KEY:
        return MEMU_API_KEY
    # Fallback to secret file
    secret_path = os.path.expanduser("~/.openclaw/secrets/memu_api_key")
    if os.path.exists(secret_path):
        with open(secret_path, "r") as f:
            return f.read().strip()
    print("Error: MEMU_API_KEY not found in env or secrets file.")
    sys.exit(1)


def fetch_memories(limit: int = 2000) -> List[Dict[str, Any]]:
    key = get_api_key()
    headers = {"X-MemU-Key": key}
    url = f"{MEMU_BASE_URL}/api/v1/memu/recent"
    params = {"limit": limit}

    print(f"Fetching recent memories from {url}...")
    try:
        resp = httpx.get(url, headers=headers, params=params, timeout=30.0)
        resp.raise_for_status()
        data = resp.json()
        return data.get("results", [])
    except Exception as e:
        print(f"Error fetching memories: {e}")
        return []


def archive_memory(memory_id: int, content: str, dry_run: bool = True):
    key = get_api_key()
    headers = {"X-MemU-Key": key, "Content-Type": "application/json"}
    
    # Since we can't update metadata easily without ID-based endpoint,
    # we'll prepend [ARCHIVED] to content via upsert logic (if supported)
    # or just log it for now.
    
    # Note: If upsert requires content_hash match, changing content creates NEW memory.
    # This is a limitation of current API.
    # We will DELETE and RE-CREATE as archived if possible.
    # But delete endpoint requires ID.
    
    # Try DELETE first
    if dry_run:
        print(f"[DRY-RUN] Would ARCHIVE memory {memory_id}: {content[:50]}...")
        return

    print(f"Archiving memory {memory_id}...")
    
    # Step 1: Delete original (if supported by ID)
    del_url = f"{MEMU_BASE_URL}/api/v1/memu/memories/{memory_id}"
    try:
        resp = httpx.delete(del_url, headers=headers, timeout=10.0)
        if resp.status_code == 200:
            print(f"  Deleted original {memory_id}")
        elif resp.status_code == 404:
             print(f"  Original {memory_id} not found (already deleted?)")
        else:
            print(f"  Failed to delete {memory_id}: {resp.status_code}")
            return # Don't re-create if delete failed
    except Exception as e:
        print(f"  Error deleting: {e}")
        return

    # Step 2: Create new archived version
    new_content = f"[ARCHIVED] {content}"
    payload = {
        "content": new_content,
        "metadata": {"status": "archived", "original_id": memory_id}
    }
    
    # Use /add or /upsert
    add_url = f"{MEMU_BASE_URL}/api/v1/memu/add" 
    try:
        resp = httpx.post(add_url, headers=headers, json=payload, timeout=10.0)
        if resp.status_code == 200:
            print(f"  Created archived copy.")
        else:
            print(f"  Failed to create archive copy: {resp.status_code}")
    except Exception as e:
        print(f"  Error creating archive: {e}")


def main():
    parser = argparse.ArgumentParser(description="Enforce TTL on stale memU memories.")
    parser.add_argument("--dry-run", action="store_true", help="Scan only, do not modify.")
    parser.add_argument("--execute", action="store_true", help="Execute changes.")
    args = parser.parse_args()

    if not args.dry_run and not args.execute:
        print("Must specify --dry-run or --execute")
        sys.exit(1)

    memories = fetch_memories()
    print(f"Found {len(memories)} memories.")

    now = datetime.datetime.now(datetime.timezone.utc)
    stale_count = 0

    for mem in memories:
        # Parse created_at
        # Format might vary. Assuming ISO 8601 from previous grep
        # "created_at": "2026-02-28T22:09:02.486387+00:00"
        created_at_str = mem.get("created_at")
        if not created_at_str:
            continue
            
        try:
            created_at = datetime.datetime.fromisoformat(created_at_str)
        except ValueError:
            continue

        age_days = (now - created_at).days
        access_count = mem.get("access_count", 0)
        metadata = mem.get("metadata", {}) or {}
        
        # Check staleness criteria
        if age_days > STALE_DAYS and access_count < MIN_ACCESS_COUNT:
            if metadata.get("permanent"):
                continue
            if "[ARCHIVED]" in mem.get("content", ""):
                continue
                
            stale_count += 1
            archive_memory(mem.get("id"), mem.get("content"), dry_run=args.dry_run)

    print(f"Total stale memories identified: {stale_count}")


if __name__ == "__main__":
    main()
