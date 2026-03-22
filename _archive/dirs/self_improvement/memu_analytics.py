#!/usr/bin/env python3
"""memU Analytics Wrapper — tracks search quality metrics for Rosie (C7 partial)."""
import os, time, json, requests
from datetime import datetime

MEMU_KEY = open(os.path.expanduser("~/.openclaw/secrets/memu_api_key")).read().strip()
BASE_URL = "https://api-production-86f5.up.railway.app"
HEADERS = {"Content-Type": "application/json", "X-API-Key": MEMU_KEY}
LOG_PATH = os.path.expanduser("~/openclaw-shared/workspace/self_improvement/memu_search_quality.jsonl")

def search_with_metrics(query: str, limit: int = 5) -> dict:
    t0 = time.time()
    r = requests.post(f"{BASE_URL}/api/v1/memu/search", headers=HEADERS,
                      json={"query": query, "limit": limit}, timeout=15)
    latency_ms = round((time.time() - t0) * 1000)
    data = r.json()
    results = data.get("results", [])
    scores = [res.get("score", 0) for res in results]
    metric = {
        "ts": datetime.utcnow().isoformat(),
        "query": query,
        "http_status": r.status_code,
        "latency_ms": latency_ms,
        "result_count": len(results),
        "top_score": max(scores) if scores else None,
        "avg_score": round(sum(scores)/len(scores), 6) if scores else None,
        "min_score": min(scores) if scores else None,
    }
    with open(LOG_PATH, "a") as f:
        f.write(json.dumps(metric) + "\n")
    return metric

if __name__ == "__main__":
    probes = ["JiraFlow outreach prospect", "agent memory decay", "Railway deployment status"]
    for q in probes:
        m = search_with_metrics(q)
        print(f"[{m['latency_ms']}ms] '{q}' → {m['result_count']} results, top_score={m['top_score']}")
