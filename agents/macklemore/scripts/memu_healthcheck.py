#!/usr/bin/env python3
import urllib.request
import json
import os

def check_url(url, name, api_key=None):
    try:
        req = urllib.request.Request(f"{url}/health")
        if api_key:
            req.add_header("X-API-Key", api_key)
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status == 200:
                print(f"✅ {name} ({url}) is UP")
            else:
                print(f"❌ {name} ({url}) returned status {response.status}")
    except Exception as e:
        print(f"❌ {name} ({url}) FAILED: {str(e)}")

if __name__ == "__main__":
    check_url("http://localhost:8000", "Local memU")
    check_url("https://api-production-86f5.up.railway.app/api/v1/memu", "Production memU", os.environ.get("MEMU_API_KEY", ""))
