#!/usr/bin/env python3
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

ENV_PATH = Path('/Volumes/Edrive/Projects/TVLY_API.env')
API_URL = 'https://api.tavily.com/search'


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def get_api_key() -> str:
    key = os.environ.get('TVLY_API_KEY') or os.environ.get('TAVILY_API_KEY')
    if key:
        return key
    load_env_file(ENV_PATH)
    key = os.environ.get('TVLY_API_KEY') or os.environ.get('TAVILY_API_KEY')
    if key:
        return key
    raise SystemExit('Missing TVLY_API_KEY/TAVILY_API_KEY and env file not found/readable: /Volumes/Edrive/Projects/TVLY_API.env')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('query')
    ap.add_argument('--max-results', type=int, default=5)
    ap.add_argument('--topic', default='general')
    ap.add_argument('--include-raw', action='store_true')
    args = ap.parse_args()

    api_key = get_api_key()
    payload = {
        'api_key': api_key,
        'query': args.query,
        'search_depth': 'advanced',
        'topic': args.topic,
        'max_results': args.max_results,
        'include_answer': True,
        'include_raw_content': args.include_raw,
    }
    req = Request(API_URL, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    with urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode('utf-8'))

    answer = data.get('answer')
    if answer:
        print(f'ANSWER:\n{answer}\n')
    for i, item in enumerate(data.get('results', []), start=1):
        print(f'[{i}] {item.get("title", "")}'.strip())
        print(item.get('url', ''))
        content = item.get('content') or item.get('raw_content') or ''
        if content:
            print(content[:1200].strip())
        print()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
