import os
import json
import urllib.request
import sys

def main():
    base_url = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app")
    api_key = os.getenv("MEMU_API_KEY")

    if not api_key:
        print("ERROR: MEMU_API_KEY not set")
        sys.exit(1)

    print(f"Checking memU health at {base_url}...")
    
    try:
        # 1. Health check
        req = urllib.request.Request(f"{base_url}/api/v1/memu/health")
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.load(resp)
            print(f"Health: {data}")
            if not data.get("ok"):
                print("FAIL: Health not OK")
                sys.exit(1)

        # 2. Upsert check
        print("Testing upsert...")
        upsert_data = json.dumps({
            "content": "smoke_test_content",
            "metadata": {"test": True, "agent": "smoke_test"}
        }).encode()
        
        req = urllib.request.Request(
            f"{base_url}/api/v1/memu/upsert",
            data=upsert_data,
            headers={"X-API-Key": api_key, "Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.load(resp)
            print(f"Upsert result: {data}")
            if not data.get("ok"):
                print("FAIL: Upsert failed")
                sys.exit(1)

        # 3. Search check
        print("Testing search...")
        search_data = json.dumps({"query": "smoke_test"}).encode()
        req = urllib.request.Request(
            f"{base_url}/api/v1/memu/search",
            data=search_data,
            headers={"X-API-Key": api_key, "Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.load(resp)
            print(f"Search result: {data}")
            if not data.get("ok"):
                print("FAIL: Search failed")
                sys.exit(1)

        print("\nSMOKE TEST (HTTP): PASS ✅")
        
    except Exception as e:
        print(f"FAIL: Request failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
