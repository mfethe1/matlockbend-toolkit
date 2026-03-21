#!/usr/bin/env python3
import urllib.request
import urllib.error
import json
import os

URLS = [
    ("Local", "http://localhost:8000/health"),
    ("Production", "https://api-production-86f5.up.railway.app/health")
]

def check_memu():
    print("=== MemU Health Check ===")
    all_good = True
    for name, url in URLS:
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=5) as response:
                status = response.getcode()
                if status == 200:
                    data = json.loads(response.read().decode('utf-8'))
                    print(f"✅ {name} MemU is UP (Status {status}) - Version: {data.get('version', 'unknown')}")
                else:
                    print(f"⚠️ {name} MemU returned Status {status}")
                    all_good = False
        except urllib.error.URLError as e:
            print(f"❌ {name} MemU is DOWN - {e.reason}")
            all_good = False
        except Exception as e:
            print(f"❌ {name} MemU check failed - {str(e)}")
            all_good = False
    
    print("=" * 25)
    return all_good

if __name__ == "__main__":
    check_memu()