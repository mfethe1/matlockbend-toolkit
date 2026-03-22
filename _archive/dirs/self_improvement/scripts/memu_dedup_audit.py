#!/usr/bin/env python3
"""
memU Dedup Audit — Rosie self-improvement tool
Identifies duplicate entries in memU by source_file metadata.
When delete endpoint is available (C7), this script can prune stale copies.
Usage: python3 memu_dedup_audit.py [--prune]  # --prune requires delete endpoint
"""
import subprocess, json, sys
from collections import defaultdict

QUERIES = [
    'BACKLOG', 'agent-coordination', 'self improvement',
    'outreach pipeline', 'memory', 'status', 'cron health',
    'JiraFlow', 'coordination root', 'trajectory'
]

def memu_search(query, k=10):
    result = subprocess.run(
        ['bash', 'tools/memu_client.sh', 'search', query],
        capture_output=True, text=True,
        cwd='/Users/mfethe/openclaw-shared/workspace'
    )
    try:
        data = json.loads(result.stdout)
        return data.get('results', [])
    except Exception as e:
        print(f"  WARN: search({query!r}) failed: {e}", file=sys.stderr)
        return []

def audit():
    all_entries = {}
    for q in QUERIES:
        for r in memu_search(q):
            all_entries[r['id']] = r

    groups = defaultdict(list)
    for id_, r in all_entries.items():
        src = r.get('metadata', {}).get('source_file', 'no-source')
        groups[src].append(id_)

    total_seen = len(all_entries)
    dup_excess = sum(len(ids) - 1 for ids in groups.values() if len(ids) > 1)
    dup_sources = {src: ids for src, ids in groups.items() if len(ids) > 1}

    print(f"=== memU Dedup Audit ===")
    print(f"Unique IDs sampled: {total_seen}")
    print(f"Excess duplicate entries: {dup_excess}")
    print(f"Sources with duplicates: {len(dup_sources)}")
    print()
    for src, ids in sorted(dup_sources.items(), key=lambda x: -len(x[1])):
        print(f"  {len(ids)}x  {src}")
        print(f"       IDs: {sorted(ids)}")
    print()
    print("ACTION NEEDED: Implement C7 (delete endpoint) to prune duplicates.")
    print("Recommended: keep lowest ID per source_file (first write), delete the rest.")
    return dup_sources

if __name__ == '__main__':
    dupes = audit()
    sys.exit(1 if dupes else 0)
