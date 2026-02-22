#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from pathlib import Path
import urllib.request
import urllib.error

BASE = os.getenv('MEMU_BASE_URL', 'https://api-production-86f5.up.railway.app').rstrip('/') + '/api/v1/memu'
KEY = os.getenv('MEMU_API_KEY', 'hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8')

ENDPOINTS = ['search', 'search-text', 'add']
HEADERS = ['X-MemU-Key', 'X-API-Key', 'x-api-key', 'Authorization']
PAYLOAD = {"query": "health", "limit": 1, "text": "healthcheck"}


def try_call(ep: str, header: str) -> tuple[int, str]:
    url = f"{BASE}/{ep}"
    body = json.dumps(PAYLOAD).encode('utf-8')
    value = KEY if header != 'Authorization' else f"Bearer {KEY}"
    req = urllib.request.Request(url, data=body, method='POST', headers={header: value, 'content-type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            txt = r.read().decode('utf-8')
            return r.status, txt[:180]
    except urllib.error.HTTPError as e:
        txt = e.read().decode('utf-8')
        return e.code, txt[:180]


def main() -> int:
    rows = []
    ok = False
    for ep in ENDPOINTS:
        for h in HEADERS:
            code, snippet = try_call(ep, h)
            rows.append({'endpoint': ep, 'header': h, 'code': code, 'snippet': snippet})
            if code == 200:
                ok = True
    payload = {'base': BASE, 'ok': ok, 'results': rows}
    latest = Path(__file__).with_name('memu_auth_diagnostics_latest.json')
    latest.write_text(json.dumps(payload, indent=2))
    print(json.dumps(payload, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
