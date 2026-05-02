import requests
import os
import sys

def check_memu():
    print("Testing local MemU...")
    try:
        r = requests.get("http://localhost:8000/health", timeout=5)
        print(f"Local health: {r.status_code}")
    except Exception as e:
        print(f"Local health check failed: {e}")

    print("\nTesting Production JiraFlow...")
    try:
        r = requests.get("https://api-production-86f5.up.railway.app/ready", timeout=5)
        print(f"Prod ready: {r.status_code}")
        print(f"Details: {r.json()}")
    except Exception as e:
        print(f"Prod ready check failed: {e}")

if __name__ == "__main__":
    check_memu()
