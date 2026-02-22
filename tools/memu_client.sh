#!/bin/bash
# memU Client — Simple CLI for all agents to use memU
# Usage:
#   memu_client.sh health
#   memu_client.sh store <agent_id> <key> <content> [namespace]
#   memu_client.sh add <agent_id> <key> <content> [namespace]   # alias for store
#   memu_client.sh list [agent_id] [namespace] [limit]
#   memu_client.sh get <memory_id>
#   memu_client.sh delete <memory_id>
#   memu_client.sh search-text <query> [agent_id] [limit]
#
# Env: MEMU_API_KEY (required), MEMU_BASE_URL (optional)

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app}"
API_KEY="${MEMU_API_KEY:-}"
if [ -z "$API_KEY" ]; then
  echo "ERROR: MEMU_API_KEY is not set. Export a valid key first." >&2
  exit 2
fi

case "$1" in
  health)
    curl -s -H "X-API-Key: $API_KEY" "$BASE_URL/api/v1/memu/health"
    ;;
  store|add)
    agent_id="${2:?agent_id required}"
    key="${3:?key required}"
    content="${4:?content required}"
    namespace="${5:-default}"
    payload="$(python3 - "$agent_id" "$key" "$content" "$namespace" <<'PY'
import json,sys
print(json.dumps({
  'agent_id': sys.argv[1],
  'key': sys.argv[2],
  'content': sys.argv[3],
  'namespace': sys.argv[4],
}))
PY
)"
    curl -s -X PUT -H "X-API-Key: $API_KEY" -H "Content-Type: application/json" \
      -d "$payload" \
      "$BASE_URL/api/v1/memu/memories"
    ;;
  list)
    agent_id="${2:-}"
    namespace="${3:-}"
    limit="${4:-50}"
    params="limit=$limit"
    [ -n "$agent_id" ] && params="$params&agent_id=$agent_id"
    [ -n "$namespace" ] && params="$params&namespace=$namespace"
    curl -s -H "X-API-Key: $API_KEY" "$BASE_URL/api/v1/memu/memories?$params"
    ;;
  get)
    id="${2:?memory_id required}"
    curl -s -H "X-API-Key: $API_KEY" "$BASE_URL/api/v1/memu/memories/$id"
    ;;
  delete)
    id="${2:?memory_id required}"
    curl -s -X DELETE -H "X-API-Key: $API_KEY" "$BASE_URL/api/v1/memu/memories/$id"
    ;;
  search-text)
    # Text search using SQL ILIKE (no embeddings needed)
    query="${2:?query required}"
    agent_id="${3:-}"
    limit="${4:-10}"
    # Use list + grep as a fallback text search
    params="limit=500"
    [ -n "$agent_id" ] && params="$params&agent_id=$agent_id"
    curl -s -H "X-API-Key: $API_KEY" "$BASE_URL/api/v1/memu/memories?$params" | \
      python3 -c "
import sys, json
data = json.load(sys.stdin)
query = '$query'.lower()
limit = $limit
results = []
for m in data.get('memories', []):
    content = (m.get('content','') + ' ' + m.get('key','')).lower()
    if query in content:
        results.append(m)
    if len(results) >= limit:
        break
print(json.dumps({'results': results, 'count': len(results)}, indent=2, default=str))
"
    ;;
  *)
    echo "Usage: $0 {health|store|list|get|delete|search-text}"
    exit 1
    ;;
esac
