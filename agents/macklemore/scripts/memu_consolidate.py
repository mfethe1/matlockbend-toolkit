#!/usr/bin/env python3
"""memU sleep-time consolidation via JiraFlow/memU API.
Avoids direct PostgreSQL access (flaky). Uses /api/v1/memu endpoints.
"""
import os, json, requests, datetime, sys
from pathlib import Path

API = "https://api-production-86f5.up.railway.app/api/v1/memu"
KEY_FILE = Path.home() / ".openclaw/secrets/memu_api_key"
KEY = (KEY_FILE.read_text().strip() if KEY_FILE.exists() else os.environ.get("MEMU_API_KEY", ""))

if not KEY:
    print("ERROR: no API key"); sys.exit(1)

H = {"X-API-Key": KEY, "Content-Type": "application/json"}
TIMEOUT = 10

def api(method, path, **kw):
    r = requests.request(method, f"{API}{path}", headers=H, timeout=TIMEOUT, **kw)
    r.raise_for_status()
    return r.json()

deduped = merged = downranked = 0

# 1. Fetch recent entries for consolidation
try:
    results = api("POST", "/search", json={"query": "status update memory", "limit": 50})
    entries = results.get("results", []) if isinstance(results, dict) else results
except Exception as e:
    print(f"WARN: search failed: {e}"); entries = []

# 2. Dedup by content hash (keep first seen, delete duplicates)
seen = {}
for e in entries[:20]:
    content = e.get("content","")
    eid = e.get("id")
    if not eid or not content: continue
    key = hash(content[:200])
    if key in seen:
        try:
            api("DELETE", f"/memories/{eid}")
            deduped += 1
        except: pass
    else:
        seen[key] = eid

# 3. Down-rank stale items (not accessed in 30+ days)
now = datetime.datetime.now(datetime.timezone.utc)
cutoff = now - datetime.timedelta(days=30)
for e in entries[:20]:
    updated = e.get("updated_at","") or e.get("created_at","")
    eid = e.get("id")
    if not eid or not updated: continue
    try:
        ts = datetime.datetime.fromisoformat(updated.replace("Z","+00:00"))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=datetime.timezone.utc)
        if ts < cutoff:
            importance = float(e.get("importance", e.get("score", 0.5)))
            if importance > 0.1:
                api("PUT", f"/memories/{eid}", json={"importance": round(importance - 0.1, 2)})
                downranked += 1
    except: pass

# 4. Write summary report
for out_dir in [
    Path("/Volumes/Edrive/Projects/agent-coordination/memory"),
    Path("/Volumes/EDrive-1/Projects/agent-coordination/memory"),
    Path.home() / "agent_coordination/memory"
]:
    if out_dir.parent.exists():
        out_dir.mkdir(parents=True, exist_ok=True)
        break

today = datetime.date.today().isoformat()
report = out_dir / f"memu-consolidation-{today}.md"
report.write_text(f"# memU Consolidation — {today}\ndeduped={deduped} / merged={merged} / downranked={downranked}\n")
print(f"DONE: deduped={deduped} merged={merged} downranked={downranked} -> {report}")
