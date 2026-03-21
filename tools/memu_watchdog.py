#!/usr/bin/env python3
"""
memU Watchdog v2.1
Comprehensive health check for memU (Postgres+pgvector on Railway).
Features:
- CRUD verification (Add -> Search -> Delete) to keep DB clean.
- Latency monitoring.
- Detailed error reporting.
- JSON output option for machine parsing.
Usage: python3 memu_watchdog.py [--json]
"""
import os
import sys
import time
import requests
import json
import uuid
import argparse

# Configuration
DEFAULT_API_BASE = "https://api-production-86f5.up.railway.app/api/v1/memu"
API_BASE = os.environ.get("MEMU_API_BASE", DEFAULT_API_BASE).rstrip("/")
MEMU_KEY_PATH = os.path.expanduser("~/.openclaw/secrets/memu_api_key")

def get_api_key():
    key = os.environ.get("MEMU_API_KEY")
    if not key and os.path.exists(MEMU_KEY_PATH):
        try:
            with open(MEMU_KEY_PATH, "r") as f:
                key = f.read().strip()
        except Exception:
            pass
    return key

def check_endpoint(url, method="GET", payload=None, headers=None, timeout=10, retries=3):
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            start = time.time()
            if method == "GET":
                resp = requests.get(url, headers=headers, timeout=timeout)
            elif method == "DELETE":
                resp = requests.delete(url, headers=headers, timeout=timeout)
            else:
                resp = requests.post(url, json=payload, headers=headers, timeout=timeout)
            duration_ms = int((time.time() - start) * 1000)

            # Retry transient server-side errors.
            if resp.status_code >= 500 and attempt < retries:
                time.sleep(min(2 ** (attempt - 1), 3))
                continue

            return resp.status_code, duration_ms, None, resp
        except Exception as e:
            last_err = str(e)
            if attempt < retries:
                time.sleep(min(2 ** (attempt - 1), 3))
                continue
            return 0, 0, last_err, None

    return 0, 0, last_err or "unknown error", None

def main():
    parser = argparse.ArgumentParser(description="memU Watchdog")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()

    api_key = get_api_key()
    if not api_key:
        print("Error: MEMU_API_KEY not found in env or ~/.openclaw/secrets/memu_api_key")
        sys.exit(1)

    headers = {
        "Content-Type": "application/json",
        "x-memu-key": api_key,
    }

    report = {
        "timestamp": int(time.time()),
        "status": "ok",
        "base_url": API_BASE,
        "checks": [],
        "latency": {}
    }

    failures = []
    created_id = None

    # 1. Health Check
    health_url = f"{API_BASE}/health"
    status, lat, err, resp = check_endpoint(health_url, headers=headers)
    report["latency"]["health"] = lat
    if status not in [200, 404]: # 404 acceptable if endpoint doesn't exist
        failures.append(f"Health check failed: HTTP {status}")
    
    # 2. Add Test Item
    test_id = f"watchdog-{uuid.uuid4()}"
    test_content = f"memU watchdog test content {test_id}"
    add_payload = {
        "content": test_content,
        "metadata": {"source": "watchdog", "test_id": test_id}
    }
    # Note: Use /memories based on common REST pattern if /add is weird
    # But previous run confirmed /add works (or at least returned auth error)
    # Let's try /memories first as it's more standard, fallback to /add if 404
    post_url = f"{API_BASE}/memories"
    status, lat, err, resp = check_endpoint(post_url, method="POST", payload=add_payload, headers=headers)
    
    if status in [404, 405]: # Fallback to /add
        post_url = f"{API_BASE}/add"
        status, lat, err, resp = check_endpoint(post_url, method="POST", payload=add_payload, headers=headers)
    
    report["latency"]["add"] = lat
    
    if err:
        failures.append(f"Add endpoint unreachable: {err}")
    elif status not in [200, 201]:
         failures.append(f"Add endpoint failed: HTTP {status} - {resp.text[:100] if resp else ''}")
    else:
        try:
            data = resp.json()
            created_id = data.get("id") or data.get("memory_id")
        except:
            failures.append("Add endpoint returned invalid JSON")

        # 3. Verify Retrieval (Search)
        time.sleep(1) # Indexing lag buffer
        search_payload = {
            "query": f"watchdog test {test_id}",
            "limit": 1,
            "min_score": 0.05
        }
        status, lat, err, resp = check_endpoint(f"{API_BASE}/search", method="POST", payload=search_payload, headers=headers)
        report["latency"]["search"] = lat
        
        if err:
            failures.append(f"Search endpoint unreachable: {err}")
        elif status != 200:
            failures.append(f"Search endpoint failed: HTTP {status}")
        else:
            try:
                data = resp.json()
                found = False
                # Handle different response formats (list or dict with results)
                items = data if isinstance(data, list) else data.get("results", [])
                for item in items:
                    meta = item.get("metadata", {}) or {}
                    # Handle nested memory object if present
                    if "memory" in item:
                        meta = item["memory"].get("metadata", {}) or {}
                    
                    if meta.get("test_id") == test_id:
                        found = True
                        break
                
                if not found:
                     failures.append("Search succeeded but did not return the inserted test item")
            except:
                failures.append("Search endpoint returned invalid JSON")

    # 4. Cleanup (Delete)
    if created_id:
        del_url = f"{API_BASE}/{created_id}"
        status, lat, err, resp = check_endpoint(del_url, method="DELETE", headers=headers)
        report["latency"]["delete"] = lat
        
        if status not in [200, 204] and status != 404:
             # try alternate path if needed
             del_url_alt = f"{API_BASE}/memories/{created_id}"
             status_alt, lat_alt, err_alt, resp_alt = check_endpoint(del_url_alt, method="DELETE", headers=headers)
             if status_alt not in [200, 204] and status_alt != 404:
                 failures.append(f"Delete failed: HTTP {status} and {status_alt}")

    # Final Reporting
    if failures:
        report["status"] = "fail"
        report["failures"] = failures
        print("MEMU_WATCHDOG_FAIL")
        for f in failures:
            print(f"- {f}")
        sys.exit(1)
    else:
        print("MEMU_WATCHDOG_OK")
        if report["latency"].get("search", 0) > 800:
            print(f"WARNING: High search latency: {report['latency']['search']}ms")

    if args.json:
        print(json.dumps(report))
        
    sys.exit(0)

if __name__ == "__main__":
    main()
