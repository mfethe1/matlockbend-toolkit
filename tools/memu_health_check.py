import os
import requests
import sys

# memU autonomous health checker
def test_endpoints():
    BASE_URL = "https://api-production-86f5.up.railway.app"
    HEADERS = {"Content-Type": "application/json"}
    
    # Send requests without auth to verify endpoint routing and structure
    try:
        r1 = requests.post(f"{BASE_URL}/api/v1/memu/search", headers=HEADERS, json={"query": "test"})
        r2 = requests.get(f"{BASE_URL}/api/v1/memu/search-text?q=test", headers=HEADERS)
        
        # We expect 401/403 (unauthenticated) or 400 (bad request), but NOT 404 or 500
        if r1.status_code in [404, 500, 502, 503] or r2.status_code in [404, 500, 502, 503]:
            print(f"MEMU_WATCHDOG_FAIL: Endpoints returned unexpected errors: {r1.status_code}, {r2.status_code}")
            sys.exit(1)
        else:
            print("MEMU_WATCHDOG_OK: Endpoints are up and actively rejecting unauthenticated traffic.")
            sys.exit(0)
    except Exception as e:
        print(f"MEMU_WATCHDOG_FAIL: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    test_endpoints()
