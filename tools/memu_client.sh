#!/bin/bash
# memU Client — resilient CLI for agents
# Usage:
#   memu_client.sh health
#   memu_client.sh auth-check
#   memu_client.sh store <agent_id> <key> <content> [namespace]
#   memu_client.sh add <agent_id> <key> <content> [namespace]
#   memu_client.sh add <content>   # shorthand (auto agent/key/namespace)
#   memu_client.sh search-text <query> [agent_id] [limit]
#   memu_client.sh search <query> [agent_id] [limit]   # alias
#   memu_client.sh recent [agent] [limit]

set -euo pipefail

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
API_KEY="${MEMU_API_KEY:-${MEMU_SHARED_SECRET:-}}"
if [ -z "$API_KEY" ] && [ -f "$HOME/.openclaw/secrets/memu_api_key" ]; then API_KEY=$(cat "$HOME/.openclaw/secrets/memu_api_key"); fi
API_BASE="${BASE_URL%/}/api/v1/memu"

ensure_api_key() {
  if [ -n "$API_KEY" ]; then
    return 0
  fi

  # Self-heal: pull live key from Railway service vars when available.
  if command -v railway >/dev/null 2>&1; then
    local rail_key
    rail_key="$(railway variables --service api --json 2>/dev/null | python3 -c 'import sys,json; d=json.load(sys.stdin); print((d.get("MEMU_API_KEY") or d.get("MEMU_SHARED_SECRET") or "").strip())' 2>/dev/null || true)"
    if [ -n "$rail_key" ]; then
      API_KEY="$rail_key"
      return 0
    fi
  fi

  # Fallback: parse workspace SECRETS.md for memU key when Railway/env are unavailable.
  local secrets_file="$(cd "$(dirname "$0")/.." && pwd)/SECRETS.md"
  if [ -f "$secrets_file" ]; then
    local secret_key
    secret_key="$(python3 -c 'import pathlib,re,sys; t=pathlib.Path(sys.argv[1]).read_text(errors="ignore"); m=re.search(r"(?im)^\s*[-*]\s*\*\*memu[^\n:]*key[^\n:]*:\*\*\s*\x60([^\x60]+)\x60", t); print((m.group(1).strip() if m else ""))' "$secrets_file")"
    if [ -n "$secret_key" ]; then
      API_KEY="$secret_key"
      return 0
    fi
  fi

  return 1
}

json_escape() {
  python3 - <<'PY' "$1"
import json,sys
print(json.dumps(sys.argv[1]))
PY
}

build_headers() {
  headers=(-H "Content-Type: application/json")
  if [ -n "$API_KEY" ]; then
    # Send both for backward/forward compatibility
    headers+=( -H "X-API-Key: $API_KEY" -H "X-MemU-Key: $API_KEY" )
  fi
}

curl_with_retry() {
  local output_file="$1"
  shift
  local max_attempts=5
  local attempt=1
  local delay=1
  local code=""

  while [ "$attempt" -le "$max_attempts" ]; do
    # Capture http_code, silence progress/error
    code=$(curl -s -o "$output_file" -w "%{http_code}" "$@" || echo "000")

    # Success: 2xx
    if [[ "$code" =~ ^2 ]]; then
      echo "$code"
      return 0
    fi

    # Terminal failure: 400, 401, 403, 404 (client errors, usually not retryable)
    if [[ "$code" =~ ^4(00|01|03|04)$ ]]; then
      echo "$code"
      return 0
    fi

    # Retryable: 429 (rate limit), 5xx (server error), 000 (network/curl error)
    if [ "$attempt" -lt "$max_attempts" ]; then
      # Exponential backoff with jitter
      local sleep_time=$(python3 -c "import random; print($delay + random.random())")
      echo "Request failed with $code. Retrying in ${sleep_time}s... (Attempt $attempt/$max_attempts)" >&2
      sleep "$sleep_time"
      delay=$((delay * 2))
    fi
    attempt=$((attempt + 1))
  done

  # Final failure
  echo "$code"
  return 1
}

print_rate_limited_state() {
  local endpoint="$1"
  cat <<JSON
{"state":"rate_limited","endpoint":"$endpoint","code":429}
JSON
}

case "${1:-}" in
  health)
    curl_with_retry /tmp/memu_health.out "$API_BASE/health" >/dev/null
    cat /tmp/memu_health.out
    ;;

  auth-check)
    ensure_api_key || { echo "ERROR: MEMU_API_KEY is not set and Railway key lookup failed" >&2; exit 2; }
    build_headers
    
    add_code=$(curl_with_retry /tmp/memu_auth_add.json -X POST "${headers[@]}" \
      -d '{"content":"auth-check","metadata":{"agent":"winnie","namespace":"coordination","source":"memu_client_auth_check"}}' \
      "$API_BASE/add")

    upsert_code=$(curl_with_retry /tmp/memu_auth_upsert.json -X POST "${headers[@]}" \
      -d '{"content":"auth-check","metadata":{"agent":"winnie","namespace":"coordination","source":"memu_client_auth_check"}}' \
      "$API_BASE/upsert")

    legacy_code=$(curl_with_retry /tmp/memu_auth_legacy.json -X PUT "${headers[@]}" \
      -d '{"agent_id":"winnie","key":"auth-check","content":"auth-check","namespace":"coordination"}' \
      "$API_BASE/memories")

    echo "add_status=$add_code add_body=$(cat /tmp/memu_auth_add.json)"
    echo "upsert_status=$upsert_code upsert_body=$(cat /tmp/memu_auth_upsert.json)"
    echo "legacy_status=$legacy_code legacy_body=$(cat /tmp/memu_auth_legacy.json)"
    
    if [ "$add_code" = "429" ] || [ "$upsert_code" = "429" ] || [ "$legacy_code" = "429" ]; then
      print_rate_limited_state "auth-check"
      exit 75
    fi
    if [[ ! "$add_code" =~ ^2 ]] && [[ ! "$upsert_code" =~ ^2 ]] && [[ ! "$legacy_code" =~ ^2 ]]; then
      exit 1
    fi
    ;;

  store|add)
    ensure_api_key || { echo "ERROR: MEMU_API_KEY is not set and Railway key lookup failed" >&2; exit 2; }
    build_headers
    # Compatibility mode: allow shorthand `add <content>` for cron/ops calls.
    if [ "$#" -eq 2 ]; then
      agent_id="${MEMU_AGENT_ID:-rosie}"
      key="auto-$(date -u +%Y%m%dT%H%M%SZ)-$$"
      content="$2"
      namespace="${MEMU_NAMESPACE:-self-improvement}"
    else
      agent_id="${2:?agent_id required}"
      key="${3:?key required}"
      content="${4:?content required}"
      namespace="${5:-default}"
    fi

    upsert_payload=$(python3 - <<'PY' "$agent_id" "$key" "$content" "$namespace"
import json,sys
print(json.dumps({
  "content": sys.argv[3],
  "metadata": {
    "agent": sys.argv[1],
    "key": sys.argv[2],
    "namespace": sys.argv[4],
    "source": "memu_client.sh"
  }
}))
PY
)

    # New contract (current): /add with retry
    add_code=$(curl_with_retry /tmp/memu_store.out -X POST "${headers[@]}" -d "$upsert_payload" "$API_BASE/add")
    if [[ "$add_code" =~ ^2 ]]; then
      cat /tmp/memu_store.out
      exit 0
    fi

    # Newer/alternate contract: /upsert with retry
    upsert_code=$(curl_with_retry /tmp/memu_store.out -X POST "${headers[@]}" -d "$upsert_payload" "$API_BASE/upsert")
    if [[ "$upsert_code" =~ ^2 ]]; then
      cat /tmp/memu_store.out
      exit 0
    fi

    # Legacy contract fallback with retry
    legacy_payload=$(python3 - <<'PY' "$agent_id" "$key" "$content" "$namespace"
import json,sys
print(json.dumps({
  "agent_id": sys.argv[1],
  "key": sys.argv[2],
  "content": sys.argv[3],
  "namespace": sys.argv[4]
}))
PY
)
    legacy_code=$(curl_with_retry /tmp/memu_store.out -X PUT "${headers[@]}" -d "$legacy_payload" "$API_BASE/memories")
    if [[ "$legacy_code" =~ ^2 ]]; then
        cat /tmp/memu_store.out
        exit 0
    fi
    echo "ERROR: All store attempts failed." >&2
    exit 1
    ;;

  search-text|search)
    ensure_api_key || { echo "ERROR: MEMU_API_KEY is not set and Railway key lookup failed" >&2; exit 2; }
    build_headers
    query="${2:?query required}"
    agent_id="${3:-}"
    limit="${4:-10}"

    if [ -n "$agent_id" ]; then
      payload=$(python3 - <<'PY' "$query" "$limit" "$agent_id"
import json,sys
print(json.dumps({"query": sys.argv[1], "limit": int(sys.argv[2]), "metadata": {"agent": sys.argv[3]}}))
PY
)
    else
      payload=$(python3 - <<'PY' "$query" "$limit"
import json,sys
print(json.dumps({"query": sys.argv[1], "limit": int(sys.argv[2])}))
PY
)
    fi

    # Preferred contract: /search-text with retry
    search_code=$(curl_with_retry /tmp/memu_search.out -X POST "${headers[@]}" -d "$payload" "$API_BASE/search-text")
    if [[ "$search_code" =~ ^2 ]]; then
      cat /tmp/memu_search.out
      exit 0
    fi
    if [ "$search_code" = "429" ]; then
      print_rate_limited_state "search-text"
      exit 75
    fi

    # Compatibility fallback: /search with retry
    search_code=$(curl_with_retry /tmp/memu_search.out -X POST "${headers[@]}" -d "$payload" "$API_BASE/search")
    if [[ "$search_code" =~ ^2 ]]; then
      cat /tmp/memu_search.out
      exit 0
    fi
    if [ "$search_code" = "429" ]; then
      print_rate_limited_state "search"
      exit 75
    fi

    # Legacy fallback: list + local grep
    params="limit=500"
    [ -n "$agent_id" ] && params="$params&agent_id=$agent_id"
    
    # Simple retry for legacy fallback
    curl_with_retry /tmp/memu_legacy_search.out "${headers[@]}" "$API_BASE/memories?$params" >/dev/null
    raw=$(cat /tmp/memu_legacy_search.out)
    python3 - <<'PY' "$query" "$limit" "$raw"
import sys,json
query = sys.argv[1].lower(); limit = int(sys.argv[2]); raw = sys.argv[3]
try:
    data = json.loads(raw) if raw else {}
except Exception:
    print(json.dumps({"error": "memu fallback list failed", "raw": raw[:300]}, indent=2))
    raise SystemExit(1)
if isinstance(data, dict) and data.get('error', {}).get('code') == 'rate_limit_exceeded':
    print(json.dumps({'error': 'memu_rate_limited', 'details': data.get('error', {})}, indent=2))
    raise SystemExit(75)
results = []
for m in data.get('memories', []):
    content = (m.get('content','') + ' ' + m.get('key','')).lower()
    if query in content:
        results.append(m)
    if len(results) >= limit:
        break
print(json.dumps({'results': results, 'count': len(results)}, indent=2, default=str))
PY
    ;;

  recent)
    ensure_api_key || { echo "ERROR: MEMU_API_KEY is not set and Railway key lookup failed" >&2; exit 2; }
    build_headers
    agent="${2:-}"
    limit="${3:-20}"
    if [ -n "$agent" ]; then
      curl -s "${headers[@]}" "$API_BASE/recent?agent=$agent&limit=$limit"
    else
      curl -s "${headers[@]}" "$API_BASE/recent?limit=$limit"
    fi
    ;;

  delete)
    # Usage: memu_client.sh delete <id>
    # Deletes a single memory entry by numeric ID (C7 delete endpoint).
    ensure_api_key || { echo "ERROR: MEMU_API_KEY is not set and Railway key lookup failed" >&2; exit 2; }
    build_headers
    mem_id="${2:?memory id required}"
    del_code=$(curl_with_retry /tmp/memu_delete.out -X DELETE "${headers[@]}" "$API_BASE/memories/$mem_id")
    echo "delete id=$mem_id status=$del_code body=$(cat /tmp/memu_delete.out)"
    if [[ "$del_code" =~ ^2 ]]; then exit 0; fi
    # Try alternate endpoint format
    del_code2=$(curl_with_retry /tmp/memu_delete2.out -X DELETE "${headers[@]}" "$API_BASE/$mem_id")
    echo "delete(alt) id=$mem_id status=$del_code2 body=$(cat /tmp/memu_delete2.out)"
    if [[ "$del_code2" =~ ^2 ]]; then exit 0; fi
    exit 1
    ;;

  dedup)
    # Usage: memu_client.sh dedup [--dry-run]
    # Finds duplicate entries by source_file metadata and deletes excess copies.
    # Keeps the entry with the lowest ID per source_file (first write wins).
    ensure_api_key || { echo "ERROR: MEMU_API_KEY is not set and Railway key lookup failed" >&2; exit 2; }
    DRY_RUN=false
    [ "${2:-}" = "--dry-run" ] && DRY_RUN=true

    echo "=== memU Dedup (C7) ==="
    SCRIPT_SELF="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
    python3 - "$DRY_RUN" "$SCRIPT_SELF" <<'PY'
import subprocess, json, sys, os
dry_run = sys.argv[1] == "true"
script_dir = os.path.dirname(os.path.abspath(sys.argv[2]))

QUERIES = [
    'BACKLOG', 'agent-coordination', 'self improvement',
    'outreach pipeline', 'memory', 'status', 'cron health',
    'JiraFlow', 'coordination root', 'trajectory'
]

def memu_search(q):
    r = subprocess.run(['bash', os.path.join(script_dir, 'memu_client.sh'), 'search', q],
                       capture_output=True, text=True)
    try: return json.loads(r.stdout).get('results', [])
    except: return []

def memu_delete(mem_id):
    r = subprocess.run(['bash', os.path.join(script_dir, 'memu_client.sh'), 'delete', str(mem_id)],
                       capture_output=True, text=True)
    return r.returncode == 0

from collections import defaultdict
all_entries = {}
for q in QUERIES:
    for r in memu_search(q):
        all_entries[r['id']] = r

groups = defaultdict(list)
for id_, r in all_entries.items():
    src = r.get('metadata', {}).get('source_file', 'no-source')
    groups[src].append(id_)

to_delete = []
for src, ids in groups.items():
    if len(ids) > 1:
        keep = min(ids)
        excess = [i for i in ids if i != keep]
        to_delete.extend(excess)

print(f"Sampled: {len(all_entries)} | Duplicates to remove: {len(to_delete)} | Dry-run: {dry_run}")

deleted, failed = 0, 0
for mem_id in to_delete:
    if dry_run:
        print(f"  [dry-run] would delete id={mem_id}")
    else:
        ok = memu_delete(mem_id)
        if ok: deleted += 1; print(f"  ✅ deleted id={mem_id}")
        else:  failed += 1;  print(f"  ❌ failed  id={mem_id}")

if not dry_run:
    print(f"Done: {deleted} deleted, {failed} failed")
PY
    ;;

  *)
    echo "Usage: $0 {health|auth-check|store|add|search-text|search|recent|delete|dedup}" >&2
    exit 1
    ;;
esac
