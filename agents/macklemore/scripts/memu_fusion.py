#!/usr/bin/env python3
import os
import sys
import json
import urllib.request
import urllib.parse
from urllib.error import URLError, HTTPError

# Macklemore Self-Improvement: Letta-style Reciprocal Rank Fusion for memU
# Combines semantic and keyword search for superior agent memory recall.

def get_api_key():
    key = os.environ.get("MEMU_API_KEY") or os.environ.get("MEMU_SHARED_SECRET")
    if key: return key
    
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
    try:
        with open(os.path.join(workspace_root, "SECRETS.md")) as f:
            for line in f:
                if "memu_" in line:
                    for w in line.replace("`", " ").split():
                        if w.startswith("memu_"):
                            return w.strip()
    except FileNotFoundError:
        pass
    print("Warning: MEMU_API_KEY not found in environment or SECRETS.md", file=sys.stderr)
    return None

def fetch_results(endpoint, payload, key):
    req = urllib.request.Request(endpoint, data=json.dumps(payload).encode('utf-8'))
    req.add_header('Content-Type', 'application/json')
    req.add_header('X-MemU-Key', key)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            res = json.loads(response.read().decode())
            # Depending on API shape, it might be a list or {"results": [...]}
            if isinstance(res, list): return res
            return res.get('results', res.get('data', []))
    except Exception as e:
        print(f"Error fetching {endpoint}: {e}", file=sys.stderr)
        return []

def main():
    if len(sys.argv) < 2:
        print("Usage: memu_fusion.py <query> [limit=5]")
        sys.exit(1)
        
    query = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    key = get_api_key()
    
    if not key:
        print("Error: MEMU_API_KEY not found.", file=sys.stderr)
        sys.exit(1)
        
    base_url = os.environ.get("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app/api/v1/memu")
    
    # Run searches
    semantic = fetch_results(f"{base_url}/search", {"query": query, "k": limit*2}, key)
    keyword = fetch_results(f"{base_url}/search-text", {"query": query, "k": limit*2}, key)
    
    # Reciprocal Rank Fusion (RRF)
    k_constant = 60
    scores = {}
    docs = {}
    
    def add_rankings(results, weight=1.0):
        for rank, doc in enumerate(results):
            # Extract ID and text based on schema (id or _id, content or text or chunk)
            doc_id = doc.get("id", doc.get("_id", hash(doc.get("content", doc.get("text", "")))))
            if doc_id not in scores:
                scores[doc_id] = 0.0
                docs[doc_id] = doc
            scores[doc_id] += weight * (1.0 / (k_constant + rank + 1))

    add_rankings(semantic, weight=1.0)
    add_rankings(keyword, weight=1.0)
    
    # Sort and return
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:limit]
    final_output = []
    for doc_id, score in ranked:
        doc = docs[doc_id]
        doc['_rrf_score'] = round(score, 4)
        final_output.append(doc)
        
    print(json.dumps(final_output, indent=2))

if __name__ == "__main__":
    main()