#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = 'https://api-production-86f5.up.railway.app/api/v1/memu'


def _load_key() -> tuple[str, str]:
    env_key = (os.getenv('MEMU_API_KEY') or os.getenv('MEMU_SHARED_SECRET') or '').strip()
    if env_key:
        return env_key, 'env:MEMU_API_KEY|MEMU_SHARED_SECRET'

    try:
        proc = subprocess.run(
            ['railway', 'variables', '--service', 'api', '--json'],
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        )
        data = json.loads(proc.stdout)
        rail_key = (data.get('MEMU_API_KEY') or data.get('MEMU_SHARED_SECRET') or '').strip()
        if rail_key:
            return rail_key, 'railway:variables:api'
    except Exception:
        pass

    secrets = Path(__file__).resolve().parents[1] / 'SECRETS.md'
    if secrets.exists():
        text = secrets.read_text(errors='ignore')
        m = re.search(r"(?im)^\s*[-*]\s*\*\*memu[^\n:]*key[^\n:]*:\*\*\s*`([^`]+)`", text)
        if m:
            return m.group(1).strip(), 'SECRETS.md'

    return '', 'missing'


KEY, KEY_SOURCE = _load_key()


def _headers(header_name='X-MemU-Key'):
    h = {'content-type': 'application/json'}
    if KEY:
        h[header_name] = KEY
    return h


def _request(method, path, payload=None, header_name='X-MemU-Key'):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers=_headers(header_name),
        method=method,
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read().decode('utf-8', 'ignore')


def _request_with_fallback(method, path, payload=None):
    # Canonical first, compatibility fallback second.
    attempts = []
    for header_name in ('X-MemU-Key', 'X-API-Key'):
        try:
            code, body = _request(method, path, payload, header_name=header_name)
            return {
                'ok': 200 <= code < 300,
                'code': code,
                'header': header_name,
                'body': body,
                'attempts': attempts,
            }
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'ignore') if e.fp else str(e)
            attempts.append({'header': header_name, 'code': e.code, 'body': body[:220]})
            if e.code not in (401, 403):
                return {
                    'ok': False,
                    'code': e.code,
                    'header': header_name,
                    'body': body,
                    'attempts': attempts,
                }
        except Exception as e:
            attempts.append({'header': header_name, 'error': str(e)})
    return {'ok': False, 'code': None, 'header': None, 'body': '', 'attempts': attempts}


def main():
    ts = datetime.now(timezone.utc).isoformat()
    out = {
        'ts': ts,
        'ok': True,
        'key_loaded': bool(KEY),
        'key_source': KEY_SOURCE,
        'checks': [],
    }

    checks = [
        ('GET', '/health', None),
        ('POST', '/search', {'query': 'memu qa gate', 'topK': 1}),
        ('POST', '/search-text', {'query': 'memu qa gate', 'limit': 1}),
        ('POST', '/add', {
            'content': f'memu_qa_gate heartbeat {ts}',
            'metadata': {'source': 'scripts/memu_qa_gate.py', 'kind': 'qa-healthcheck'},
        }),
    ]

    for method, path, payload in checks:
        result = _request_with_fallback(method, path, payload)
        body = result.get('body', '')
        item = {
            'name': f'{method} {path}',
            'ok': result['ok'],
            'code': result.get('code'),
            'header': result.get('header'),
            'attempts': result.get('attempts', []),
            'snippet': body[:220],
        }
        out['checks'].append(item)
        out['ok'] = out['ok'] and result['ok']

    print(json.dumps(out, indent=2))
    sys.exit(0 if out['ok'] else 2)


if __name__ == '__main__':
    main()
