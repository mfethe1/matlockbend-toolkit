import os
import sys
import requests
import json
from collections import defaultdict

# Use the key from the environment or default
MEMU_API_KEY = os.environ.get("MEMU_API_KEY")
if not MEMU_API_KEY:
    # Fallback to reading the file if env var is missing
    try:
        with open(os.path.expanduser("~/.openclaw/secrets/memu_api_key"), "r") as f:
            MEMU_API_KEY = f.read().strip()
    except Exception as e:
        print(f"Error reading API key: {e}")
        sys.exit(1)

URL = "https://api-production-86f5.up.railway.app/api/v1/memu/search-text"
HEADERS = {
    "Content-Type": "application/json",
    "X-API-Key": MEMU_API_KEY
}

def find_duplicates():
    # Search for a broad term to get a lot of results
    payload = {"query": "test", "limit": 100} 
    try:
        response = requests.post(URL, headers=HEADERS, json=payload)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        print(f"API Error: {e}")
        sys.exit(1)

    if not data.get("ok"):
        print("API returned not ok")
        sys.exit(1)

    content_map = defaultdict(list)
    results = data.get("results", [])
    
    for item in results:
        content_hash = hash(item.get("content", ""))
        content_map[content_hash].append(item["id"])

    dupes_found = 0
    for ch, ids in content_map.items():
        if len(ids) > 1:
            dupes_found += 1
            print(f"Duplicate content found for IDs: {ids}")

    if dupes_found == 0:
        print("No exact duplicates found in sample.")
    else:
        print(f"Found {dupes_found} sets of duplicates.")

if __name__ == "__main__":
    find_duplicates()
