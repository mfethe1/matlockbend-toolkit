#!/usr/bin/env python3
"""
Simple memU client that handles authentication and basic operations.
It checks ~/.openclaw/secrets/memu_api_key if JIRAFLOW_API_KEY is missing.
"""
import os
import sys
import json
import requests
from pathlib import Path

# Load API Key
api_key = os.environ.get("JIRAFLOW_API_KEY")
if not api_key:
    key_file = Path.home() / ".openclaw" / "secrets" / "memu_api_key"
    if key_file.exists():
        api_key = key_file.read_text().strip()

if not api_key:
    print("Error: Missing JIRAFLOW_API_KEY and ~/.openclaw/secrets/memu_api_key", file=sys.stderr)
    sys.exit(1)

BASE_URL = "https://api-production-86f5.up.railway.app/api/v1/memu"

def search(query, limit=5):
    try:
        resp = requests.post(
            f"{BASE_URL}/search-text",
            headers={"X-API-Key": api_key, "Content-Type": "application/json"},
            json={"query": query, "limit": limit},
            timeout=10
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"Search failed: {e}", file=sys.stderr)
        return []

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: memu_client.py <search query>", file=sys.stderr)
        sys.exit(1)
    
    query = " ".join(sys.argv[1:])
    results = search(query)
    print(json.dumps(results, indent=2))
