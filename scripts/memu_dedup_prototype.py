import requests
import json
import os
import sys

# MemU Dedup Prototype
# Uses the live MemU API to detect near-duplicate memories

API_BASE = "https://api-production-86f5.up.railway.app/api/v1/memu"
API_KEY = os.environ.get("MEMU_API_KEY") # Sourced from env
if not API_KEY:
    # Try local fallback or error out
    try:
        with open(os.path.expanduser("~/.openclaw/secrets/memu_api_key")) as f:
            API_KEY = f.read().strip()
    except:
        print("Error: MEMU_API_KEY env var or ~/.openclaw/secrets/memu_api_key file required")
        sys.exit(1)

HEADERS = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

def check_duplicates(namespace="agent-memory", threshold=0.90):
    print(f"Checking for duplicates in namespace '{namespace}' with threshold {threshold}...")
    
    # 1. Fetch all memories (using search with empty query to get recent)
    # Note: Using search-text for broad retrieval
    try:
        response = requests.post(f"{API_BASE}/search-text", headers=HEADERS, json={
            "query": "system improvement log", # Generic query to catch logs
            "namespace": namespace,
            "limit": 50 
        })
        response.raise_for_status()
        memories = response.json().get("results", [])
    except Exception as e:
        print(f"Error fetching memories: {e}")
        return

    print(f"Fetched {len(memories)} candidates.")
    
    # 2. Naive O(N^2) comparison on text content (since we don't have raw vectors here)
    # Real implementation would use vector similarity on backend
    duplicates = []
    seen_ids = set()

    for i, mem1 in enumerate(memories):
        if mem1['id'] in seen_ids: continue
        
        cluster = [mem1]
        text1 = mem1.get('content', '') or mem1.get('text', '')
        
        for j, mem2 in enumerate(memories):
            if i == j or mem2['id'] in seen_ids: continue
            
            text2 = mem2.get('content', '') or mem2.get('text', '')
            
            # Simple Jaccard similarity for text prototype
            set1 = set(text1.split())
            set2 = set(text2.split())
            if not set1 or not set2: continue
            
            intersection = len(set1.intersection(set2))
            union = len(set1.union(set2))
            similarity = intersection / union if union > 0 else 0
            
            if similarity >= threshold:
                cluster.append(mem2)
                seen_ids.add(mem2['id'])
        
        if len(cluster) > 1:
            duplicates.append(cluster)
            seen_ids.add(mem1['id'])

    # 3. Report
    if not duplicates:
        print("✅ No near-duplicates found in sample.")
    else:
        print(f"⚠️ Found {len(duplicates)} duplicate clusters:")
        for idx, cluster in enumerate(duplicates):
            print(f"\nCluster {idx+1} ({len(cluster)} items):")
            for item in cluster:
                content = item.get('content', '') or item.get('text', '')
                print(f"  - [{item['id']}] {content[:60]}...")

if __name__ == "__main__":
    check_duplicates()
