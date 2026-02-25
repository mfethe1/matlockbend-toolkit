#!/usr/bin/env python3
import json, os, time, pathlib, requests
from datetime import datetime, timezone

RETRYABLE_STATUS = {429, 500, 502, 503, 504}

def request_with_retry(method, url, *, attempts=3, backoff=1.2, **kwargs):
    """Best-effort retry wrapper for transient API errors."""
    last = None
    for i in range(attempts):
        try:
            resp = requests.request(method, url, **kwargs)
            if resp.status_code not in RETRYABLE_STATUS:
                return resp, i
            last = resp
        except requests.RequestException as e:
            last = e
        if i < attempts - 1:
            time.sleep(backoff * (i + 1))
    return last, attempts - 1

ROOT = pathlib.Path('/Users/mfethe/openclaw-shared/workspace')
CFG = ROOT / 'tools' / 'memu_research_queries.json'
OUT_DIR = ROOT / 'memu-dashboard' / 'reports' / 'research-pulse'
OUT_DIR.mkdir(parents=True, exist_ok=True)

brave_key = os.getenv('BRAVE_API_KEY')
firecrawl_key = os.getenv('FIRECRAWL_API_KEY')

cfg = json.loads(CFG.read_text())
queries = cfg.get('brave_queries', [])
urls = cfg.get('firecrawl_urls', [])

stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
report = {
    'ts': stamp,
    'brave': [],
    'firecrawl': [],
    'errors': []
}

if brave_key:
    for q in queries:
        try:
            r, retries = request_with_retry(
                'GET',
                'https://api.search.brave.com/res/v1/web/search',
                params={'q': q, 'count': 5, 'country': 'US', 'search_lang': 'en', 'freshness': 'pm'},
                headers={'X-Subscription-Token': brave_key, 'Accept': 'application/json'},
                timeout=20,
            )
            if isinstance(r, Exception):
                raise r
            row = {'query': q, 'status': r.status_code, 'retries': retries, 'results': []}
            if r.ok:
                data = r.json()
                items = (((data or {}).get('web') or {}).get('results') or [])[:5]
                for it in items:
                    row['results'].append({
                        'title': it.get('title'),
                        'url': it.get('url'),
                        'description': (it.get('description') or '')[:240]
                    })
            else:
                row['error'] = r.text[:200]
            report['brave'].append(row)
        except Exception as e:
            report['errors'].append(f'brave:{q}:{type(e).__name__}:{e}')
else:
    report['errors'].append('missing BRAVE_API_KEY')

if firecrawl_key:
    for u in urls[:5]:
        try:
            r, retries = request_with_retry(
                'POST',
                'https://api.firecrawl.dev/v1/scrape',
                headers={'Authorization': f'Bearer {firecrawl_key}', 'Content-Type': 'application/json'},
                json={'url': u, 'formats': ['markdown'], 'onlyMainContent': True},
                timeout=30,
            )
            if isinstance(r, Exception):
                raise r
            row = {'url': u, 'status': r.status_code, 'retries': retries}
            if r.ok:
                d = r.json().get('data', {})
                md = d.get('markdown', '')
                row['title'] = (d.get('metadata') or {}).get('title')
                row['snippet'] = md[:600]
            else:
                row['error'] = r.text[:200]
            report['firecrawl'].append(row)
            time.sleep(0.7)
        except Exception as e:
            report['errors'].append(f'firecrawl:{u}:{type(e).__name__}:{e}')
else:
    report['errors'].append('missing FIRECRAWL_API_KEY')

json_path = OUT_DIR / f'{stamp}.json'
md_path = OUT_DIR / f'{stamp}.md'
json_path.write_text(json.dumps(report, indent=2))

lines = [f'# memU Research Pulse {stamp}', '']
lines.append('## Brave Search')
for b in report['brave']:
    lines.append(f"- Query: {b['query']} (status={b['status']}, retries={b.get('retries', 0)})")
    for it in b.get('results', [])[:3]:
        lines.append(f"  - {it.get('title')} — {it.get('url')}")
lines.append('')
lines.append('## Firecrawl Scrapes')
for f in report['firecrawl']:
    lines.append(f"- URL: {f['url']} (status={f['status']}, retries={f.get('retries', 0)})")
    if f.get('title'):
        lines.append(f"  - Title: {f['title']}")
lines.append('')
if report['errors']:
    lines.append('## Errors')
    for e in report['errors']:
        lines.append(f'- {e}')

md_path.write_text('\n'.join(lines) + '\n')
print(str(md_path))
