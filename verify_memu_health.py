#!/usr/bin/env python3
import urllib.request
import json
import os
import sys

def check_jira_flow_ready():
    url = "https://api-production-86f5.up.railway.app/ready"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Lenny-Health-Monitor'})
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                data = json.loads(response.read().decode())
                if data.get('status') == 'ready':
                    print("✅ JiraFlow Ready Check: PASS")
                else:
                    print(f"⚠️ JiraFlow Ready Check: DEGRADED - {data}")
                    return False
    except Exception as e:
        print(f"❌ JiraFlow Ready Check: FAIL - {e}")
        return False
    return True

if __name__ == "__main__":
    success = check_jira_flow_ready()
    if not success:
        sys.exit(1)
