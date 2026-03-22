#!/usr/bin/env python3
"""One-shot Schwab OAuth capture helper.

Flow:
1. Prints auth URL and optionally opens it in browser.
2. Accepts full redirect URL (prompt or --redirect-url).
3. Extracts + URL-decodes the auth code correctly.
4. Exchanges for token using existing SchwabClient.
5. Saves token locally and mirrors token/redirect metadata to Edrive if mounted,
   otherwise to a local fallback directory for later sync.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.parse
import warnings
from datetime import datetime, timezone
from pathlib import Path

try:
    from urllib3.exceptions import NotOpenSSLWarning
    warnings.filterwarnings('ignore', category=NotOpenSSLWarning)
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from schwab_client import SchwabClient  # noqa: E402

PRIMARY_EDRIVE = Path('/Volumes/Edrive/Projects/agent-coordination/shared-secrets/schwab')
SECONDARY_EDRIVE = Path('/Volumes/EDrive-1/Projects/agent-coordination/shared-secrets/schwab')
LOCAL_FALLBACK = ROOT / 'artifacts' / 'schwab-auth'


def storage_root() -> Path:
    for path in (PRIMARY_EDRIVE, SECONDARY_EDRIVE):
        if path.exists():
            path.mkdir(parents=True, exist_ok=True)
            return path
    LOCAL_FALLBACK.mkdir(parents=True, exist_ok=True)
    return LOCAL_FALLBACK


def extract_code(redirect_url: str) -> str:
    cleaned = redirect_url.strip().strip("'").strip('"')
    if not cleaned or cleaned == 'FULL_REDIRECT_URL':
        raise ValueError('Redirect URL placeholder detected. Paste the full https://127.0.0.1/?code=... URL from Schwab.')
    if 'code=' not in cleaned:
        raise ValueError('Redirect URL missing code=. Paste the full https://127.0.0.1/?code=... URL from Schwab.')
    raw = cleaned.split('code=', 1)[1].split('&', 1)[0]
    code = urllib.parse.unquote(raw)
    if '@' not in code:
        raise ValueError('Decoded auth code looks wrong (missing trailing @). Re-run auth and paste the full redirect URL.')
    return code


def maybe_open(url: str) -> None:
    try:
        subprocess.run(['open', url], check=False)
    except Exception:
        pass


def persist_metadata(store: Path, redirect_url: str, token: dict) -> None:
    ts = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    meta = {
        'captured_at': ts,
        'redirect_url': redirect_url,
        'token_path': str((ROOT / 'schwab_token.json').resolve()),
        'expires_at': token.get('expires_at'),
        'has_refresh_token': bool(token.get('refresh_token')),
        'storage_mode': 'edrive' if store != LOCAL_FALLBACK else 'local-fallback',
    }
    (store / 'latest_redirect.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    # Mirror sanitized token metadata only; actual token stays in schwab_token.json written by client.
    token_meta = {
        'captured_at': ts,
        'expires_at': token.get('expires_at'),
        'token_type': token.get('token_type'),
        'scope': token.get('scope'),
        'has_refresh_token': bool(token.get('refresh_token')),
    }
    (store / 'latest_token_meta.json').write_text(json.dumps(token_meta, indent=2) + '\n', encoding='utf-8')


def main() -> None:
    parser = argparse.ArgumentParser(description='Schwab OAuth one-shot capture helper')
    parser.add_argument('--redirect-url', default='', help='Full redirect URL from Schwab')
    parser.add_argument('--no-open', action='store_true', help='Do not auto-open the browser auth URL')
    args = parser.parse_args()

    client = SchwabClient()
    auth_url = client.auth_url()

    redirect_url = args.redirect_url.strip()
    if not redirect_url:
        print('\nSchwab auth URL:\n')
        print(auth_url)
        print()
        if not args.no_open:
            maybe_open(auth_url)
        redirect_url = input('Paste full redirect URL after approval: ').strip()

    try:
        code = extract_code(redirect_url)
        token = client.exchange_code_for_token(code)
    except Exception as exc:
        print(json.dumps({
            'status': 'error',
            'error': str(exc),
            'hint': 'Run the script again, approve Schwab, and paste the full https://127.0.0.1/?code=... redirect URL immediately.'
        }, indent=2))
        raise SystemExit(1)

    store = storage_root()
    persist_metadata(store, redirect_url, token)

    print(json.dumps({
        'status': 'ok',
        'token_path': str((ROOT / 'schwab_token.json').resolve()),
        'expires_at': token.get('expires_at'),
        'mirror_path': str(store.resolve()),
        'next_step': 'Run python3 preflight.py to verify live account access.'
    }, indent=2))


if __name__ == '__main__':
    main()
